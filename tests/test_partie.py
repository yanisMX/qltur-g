"""Ticket 02 : partie. Seam : API HTTP (TestClient), générateur espion et horloge injectés.

Contrat testé (architecture.md) :
- `create_app(clock=, generateur=, reglages=, rng=)` ; le générateur a `generer(theme, nombre)`.
- POST /api/rooms/{code}/start {theme, count} -> 200 RoomState ; 401, 403 « Réservé à l'hôte »,
  409 « Partie en cours », 422.
- POST /api/rooms/{code}/answer {question, choice} -> 200 {"locked": true} ; 409, 422.
- GET /api/rooms/{code} -> RoomState : state, players[{pseudo, host, score, answered}],
  question{index, total, text, choices, flag, remaining_ms, answered_count, my_choice, correct},
  ranking [{rank, pseudo, score}], message.
- Question d'essai : texte « Question i ? », choix « Bonne i » + 3 « Faux », bonne réponse
  en position 0 avant le mélange du démarrage.
"""

import importlib
import random
import re
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

DAY = 24 * 3600
DRAPEAU = re.compile(r"^[\U0001F1E6-\U0001F1FF]{2}$")


class Clock:
    def __init__(self) -> None:
        self.now = 1_800_000_000.0

    def __call__(self) -> float:
        return self.now


class Espion:
    """Générateur espion : note les appels, peut bloquer jusqu'à `libere`."""

    def __init__(self, bloque: bool = False, delai: float = 0.0) -> None:
        self.appels: list[tuple[Any, int]] = []
        self.entre = threading.Event()
        self.libere = threading.Event()
        self.bloque = bloque
        self.delai = delai

    def generer(self, theme: Any, nombre: int) -> list[Any]:
        self.appels.append((theme, nombre))
        self.entre.set()
        if self.bloque:
            self.libere.wait(10)
        if self.delai:
            threading.Event().wait(self.delai)
        question: Any = importlib.import_module("qltur_g.questions").Question
        return [
            question(
                texte=f"Question {i} ?",
                choix=(f"Bonne {i}", f"Faux A {i}", f"Faux B {i}", f"Faux C {i}"),
                correct=0,
                drapeau=None,
            )
            for i in range(nombre)
        ]

    def verifier_theme(self, texte: str) -> None:
        return None


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return path


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def espion() -> Espion:
    return Espion()


def fabrique(clock: Clock, generateur: Any = None) -> TestClient:
    create_app: Any = importlib.import_module("qltur_g.api").create_app
    if generateur is None:
        return TestClient(create_app(clock=clock))
    return TestClient(create_app(clock=clock, generateur=generateur, rng=random.Random(7)))


@pytest.fixture
def client(db_path: Path, clock: Clock, espion: Espion) -> TestClient:
    return fabrique(clock, espion)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def salle(client: TestClient, *pseudos: str) -> tuple[str, list[str]]:
    """Crée un salon avec le premier pseudo, fait entrer les autres. Rend (code, jetons)."""
    r = client.post("/api/rooms", json={"pseudo": pseudos[0]})
    assert r.status_code == 201
    code = r.json()["code"]
    jetons = [r.json()["token"]]
    for pseudo in pseudos[1:]:
        j = client.post(f"/api/rooms/{code}/join", json={"pseudo": pseudo})
        assert j.status_code == 200
        jetons.append(j.json()["token"])
    return code, jetons


def vue(client: TestClient, code: str, token: str) -> dict[str, Any]:
    r = client.get(f"/api/rooms/{code}", headers=auth(token))
    assert r.status_code == 200
    body: dict[str, Any] = r.json()
    return body


def lancer(
    client: TestClient, code: str, token: str, count: int = 5, theme: str = "culture"
) -> Any:
    return client.post(
        f"/api/rooms/{code}/start", json={"theme": theme, "count": count}, headers=auth(token)
    )


def repondre(client: TestClient, code: str, token: str, juste: bool = True) -> Any:
    """Répond à la question ouverte : le texte « Bonne » trouve la bonne place malgré le mélange."""
    q = vue(client, code, token)["question"]
    choix = next(i for i, c in enumerate(q["choices"]) if c.startswith("Bonne") == juste)
    return client.post(
        f"/api/rooms/{code}/answer",
        json={"question": q["index"], "choice": choix},
        headers=auth(token),
    )


def score(client: TestClient, code: str, token: str, pseudo: str) -> int:
    joueurs = vue(client, code, token)["players"]
    return int(next(p["score"] for p in joueurs if p["pseudo"] == pseudo))


def jouer_tout(
    client: TestClient, clock: Clock, code: str, jetons: list[str], justes: list[bool]
) -> list[int]:
    """Joue toute la partie ; rend la position de « Bonne i » dans chaque question."""
    positions: list[int] = []
    while vue(client, code, jetons[0])["state"] == "question":
        q = vue(client, code, jetons[0])["question"]
        positions.append(next(i for i, c in enumerate(q["choices"]) if c.startswith("Bonne")))
        for jeton, juste in zip(jetons, justes, strict=True):
            assert repondre(client, code, jeton, juste).status_code == 200
        assert vue(client, code, jetons[0])["state"] == "revelation"
        clock.now += 5
    return positions


# --- critère 5 : réglages et lancement réservés à l'hôte ----------


def test_critere_5_l_hote_lance_la_partie(client: TestClient, espion: Espion) -> None:
    code, (hote, _) = salle(client, "Camille", "Yanis")
    r = lancer(client, code, hote)
    assert r.status_code == 200
    assert r.json()["state"] == "question"
    assert len(espion.appels) == 1


def test_critere_5_un_non_hote_ne_peut_pas_lancer_par_l_api(
    client: TestClient, espion: Espion
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    r = lancer(client, code, invite)
    assert r.status_code == 403
    assert r.json()["detail"] == "Réservé à l'hôte"
    assert espion.appels == []
    assert vue(client, code, hote)["state"] == "attente"


def test_critere_5_lancer_sans_jeton_est_refuse(client: TestClient, espion: Espion) -> None:
    code, _ = salle(client, "Camille")
    r = client.post(f"/api/rooms/{code}/start", json={"theme": "culture", "count": 5})
    assert r.status_code == 401
    assert espion.appels == []


@pytest.mark.parametrize(
    "corps",
    [
        {"theme": "culture", "count": 7},
        {"theme": "culture", "count": "10"},
        {"theme": "culture", "count": True},
        {"theme": "culture", "count": 10.0},
        {"theme": "culture"},
        {"theme": "inconnu", "count": 5},
        {"theme": 5, "count": 5},
    ],
)
def test_critere_5_des_reglages_hors_liste_donnent_422_sans_generation(
    client: TestClient, espion: Espion, corps: dict[str, Any]
) -> None:
    code, (hote,) = salle(client, "Camille")
    r = client.post(f"/api/rooms/{code}/start", json=corps, headers=auth(hote))
    assert r.status_code == 422
    assert espion.appels == []
    assert vue(client, code, hote)["state"] == "attente"


def test_critere_5_lancer_pendant_une_partie_est_refuse(client: TestClient, espion: Espion) -> None:
    code, (hote,) = salle(client, "Camille")
    assert lancer(client, code, hote).status_code == 200
    r = lancer(client, code, hote)
    assert r.status_code == 409
    assert r.json()["detail"] == "Partie en cours"
    assert len(espion.appels) == 1


def test_critere_5_deux_lancements_simultanes_ne_generent_qu_une_fois(
    db_path: Path, clock: Clock
) -> None:
    """C10 : un 200 et un 409, une seule génération."""
    espion = Espion(delai=0.3)
    client = fabrique(clock, espion)
    code, (hote,) = salle(client, "Camille")
    with ThreadPoolExecutor(2) as pool:
        futurs = [pool.submit(lancer, client, code, hote) for _ in range(2)]
        statuts = sorted(f.result(timeout=20).status_code for f in futurs)
    assert statuts == [200, 409]
    assert len(espion.appels) == 1


# --- critère 7 : génération et générateur factice ----------


def test_critere_7_pendant_la_generation_tous_les_appareils_voient_generation(
    db_path: Path, clock: Clock
) -> None:
    espion = Espion(bloque=True)
    client = fabrique(clock, espion)
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    with ThreadPoolExecutor(1) as pool:
        futur = pool.submit(lancer, client, code, hote)
        assert espion.entre.wait(10)
        assert vue(client, code, invite)["state"] == "generation"
        assert vue(client, code, hote)["state"] == "generation"
        espion.libere.set()
        r = futur.result(timeout=20)
    assert r.status_code == 200
    assert vue(client, code, invite)["state"] == "question"


@pytest.mark.parametrize("nombre", [5, 10, 15])
def test_critere_7_la_partie_demarre_avec_le_nombre_choisi_et_4_choix(
    client: TestClient, espion: Espion, nombre: int
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    r = lancer(client, code, hote, count=nombre)
    assert r.status_code == 200
    assert espion.appels[0][1] == nombre
    q = vue(client, code, invite)["question"]
    assert q["total"] == nombre
    assert len(q["choices"]) == 4
    assert len(set(q["choices"])) == 4


def test_critere_7_les_choix_sont_melanges_au_demarrage(client: TestClient, clock: Clock) -> None:
    code, jetons = salle(client, "Camille", "Yanis")
    assert lancer(client, code, jetons[0], count=15).status_code == 200
    positions = jouer_tout(client, clock, code, jetons, [True, False])
    assert len(positions) == 15
    assert set(positions) != {0}


@pytest.mark.parametrize("cle", ["culture", "geographie", "histoire", "drapeaux"])
def test_critere_7_le_generateur_factice_donne_des_questions_valides(cle: str) -> None:
    questions: Any = importlib.import_module("qltur_g.questions")
    factice: Any = importlib.import_module("qltur_g.generateur").GenerateurFactice()
    resultat = factice.generer(questions.Propose(cle), 10)
    assert len(resultat) == 10
    for q in resultat:
        assert q.texte.strip()
        assert len(q.choix) == 4
        assert len(set(q.choix)) == 4
        assert all(c.strip() for c in q.choix)
        assert q.correct in {0, 1, 2, 3}


def test_critere_7_sans_cle_l_application_utilise_le_generateur_factice(
    db_path: Path, clock: Clock
) -> None:
    client = fabrique(clock)
    code, (hote,) = salle(client, "Camille")
    assert lancer(client, code, hote, count=5).status_code == 200
    q = vue(client, code, hote)["question"]
    assert q["text"].strip()
    assert len(set(q["choices"])) == 4


# --- critère 12 : drapeaux en emoji ----------


def test_critere_12_le_generateur_factice_donne_un_drapeau_emoji_aux_questions_drapeaux() -> None:
    questions: Any = importlib.import_module("qltur_g.questions")
    factice: Any = importlib.import_module("qltur_g.generateur").GenerateurFactice()
    for q in factice.generer(questions.Propose("drapeaux"), 15):
        assert q.drapeau is not None
        assert DRAPEAU.match(q.drapeau)


def test_critere_12_la_vue_d_une_question_drapeaux_porte_l_emoji(
    db_path: Path, clock: Clock
) -> None:
    client = fabrique(clock)
    code, (hote,) = salle(client, "Camille")
    assert lancer(client, code, hote, theme="drapeaux").status_code == 200
    flag = vue(client, code, hote)["question"]["flag"]
    assert DRAPEAU.match(flag)


# --- critère 9 : chrono du serveur, hors délai, seconde réponse ----------


def test_critere_9_le_chrono_de_15_s_est_calcule_par_le_serveur(
    client: TestClient, clock: Clock
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    assert vue(client, code, invite)["question"]["remaining_ms"] == 15000
    clock.now += 5
    assert vue(client, code, invite)["question"]["remaining_ms"] == 10000


def test_critere_9_une_reponse_apres_l_echeance_est_refusee_et_vaut_0(
    client: TestClient, clock: Clock
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    clock.now += 15.01
    r = repondre(client, code, hote)
    assert r.status_code == 409
    vu = vue(client, code, invite)
    assert vu["state"] == "revelation"
    assert score(client, code, invite, "Camille") == 0
    assert vu["question"]["my_choice"] is None


def test_critere_9_une_seconde_reponse_est_refusee_et_la_premiere_est_gardee(
    client: TestClient,
) -> None:
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    assert repondre(client, code, hote, juste=True).status_code == 200
    premier = vue(client, code, hote)["question"]["my_choice"]
    r = repondre(client, code, hote, juste=False)
    assert r.status_code == 409
    assert r.json()["detail"] == "Réponse déjà envoyée"
    assert vue(client, code, hote)["question"]["my_choice"] == premier


def test_critere_9_deux_envois_simultanes_ne_comptent_qu_une_reponse(client: TestClient) -> None:
    """C06 : un 200 et un 409 ; le choix gardé est celui du 200."""
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    q = vue(client, code, hote)["question"]

    def envoyer(choix: int) -> Any:
        return client.post(
            f"/api/rooms/{code}/answer",
            json={"question": q["index"], "choice": choix},
            headers=auth(hote),
        )

    with ThreadPoolExecutor(2) as pool:
        r1, r2 = (f.result(timeout=20) for f in [pool.submit(envoyer, 0), pool.submit(envoyer, 1)])
    assert sorted([r1.status_code, r2.status_code]) == [200, 409]
    gagnant = 0 if r1.status_code == 200 else 1
    assert vue(client, code, hote)["question"]["my_choice"] == gagnant
    assert vue(client, code, hote)["question"]["answered_count"] == 1


@pytest.mark.parametrize(
    "corps",
    [
        {"choice": True},
        {"choice": "1"},
        {"choice": 4},
        {"choice": -1},
        {"choice": 1.0},
        {"choice": None},
        {},
    ],
)
def test_critere_9_une_reponse_mal_formee_donne_422_et_ne_compte_pas(
    client: TestClient, corps: dict[str, Any]
) -> None:
    """C07 par l'entrée exposée (F-014)."""
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    index = vue(client, code, hote)["question"]["index"]
    r = client.post(
        f"/api/rooms/{code}/answer", json={"question": index, **corps}, headers=auth(hote)
    )
    assert r.status_code == 422
    assert vue(client, code, hote)["question"]["answered_count"] == 0


@pytest.mark.parametrize("question", [True, "0", 1.0])
def test_critere_9_un_index_de_question_mal_type_donne_422(
    client: TestClient, question: Any
) -> None:
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    r = client.post(
        f"/api/rooms/{code}/answer", json={"question": question, "choice": 0}, headers=auth(hote)
    )
    assert r.status_code == 422


def test_critere_9_l_index_d_une_autre_question_est_refuse(client: TestClient) -> None:
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    ouverte = vue(client, code, hote)["question"]["index"]
    r = client.post(
        f"/api/rooms/{code}/answer", json={"question": ouverte + 1, "choice": 0}, headers=auth(hote)
    )
    assert r.status_code in {409, 422}
    assert vue(client, code, hote)["question"]["answered_count"] == 0


def test_critere_9_l_index_d_une_autre_question_donne_409_aucune_question_ouverte(
    client: TestClient,
) -> None:
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    ouverte = vue(client, code, hote)["question"]["index"]
    r = client.post(
        f"/api/rooms/{code}/answer", json={"question": ouverte + 1, "choice": 0}, headers=auth(hote)
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "Aucune question ouverte"


def test_critere_9_une_reponse_tardive_donne_409_aucune_question_ouverte(
    client: TestClient, clock: Clock
) -> None:
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    clock.now += 15.01
    r = repondre(client, code, hote)
    assert r.status_code == 409
    assert r.json()["detail"] == "Aucune question ouverte"


def test_critere_9_repondre_hors_question_est_refuse(client: TestClient) -> None:
    code, (hote,) = salle(client, "Camille")
    r = client.post(
        f"/api/rooms/{code}/answer", json={"question": 0, "choice": 0}, headers=auth(hote)
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "Aucune question ouverte"


def test_critere_9_repondre_sans_jeton_est_refuse(client: TestClient) -> None:
    code, (hote,) = salle(client, "Camille")
    lancer(client, code, hote)
    r = client.post(f"/api/rooms/{code}/answer", json={"question": 0, "choice": 0})
    assert r.status_code == 401


def test_critere_9_l_identite_vient_du_jeton_et_pas_du_corps(client: TestClient) -> None:
    """F-007 : un champ `pseudo` du corps ne change pas qui répond."""
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    index = vue(client, code, invite)["question"]["index"]
    r = client.post(
        f"/api/rooms/{code}/answer",
        json={"question": index, "choice": 0, "pseudo": "Camille", "player": "Camille"},
        headers=auth(invite),
    )
    assert r.status_code == 200
    joueurs = {p["pseudo"]: p["answered"] for p in vue(client, code, hote)["players"]}
    assert joueurs == {"Camille": False, "Yanis": True}


# --- critère 10 : score ----------


@pytest.mark.parametrize(
    ("juste", "ecoule", "attendu"),
    [
        (True, 0, 1000),
        (True, 3, 900),
        (True, 7.5, 750),
        (True, 15, 500),
        (True, 15.01, 0),
        (False, 0, 0),
        (False, 15, 0),
    ],
)
def test_critere_10_points_decroissent_de_1000_a_500(
    juste: bool, ecoule: float, attendu: int
) -> None:
    partie: Any = importlib.import_module("qltur_g.partie")
    assert partie.points(juste, ecoule) == attendu


@pytest.mark.parametrize(
    ("delai", "juste", "attendu"),
    [(0, True, 1000), (7.5, True, 750), (15.0, True, 500), (0, False, 0)],
)
def test_critere_10_le_score_de_l_api_suit_la_rapidite(
    client: TestClient, clock: Clock, delai: float, juste: bool, attendu: int
) -> None:
    code, (hote,) = salle(client, "Camille")
    lancer(client, code, hote)
    clock.now += delai
    assert repondre(client, code, hote, juste).status_code == 200
    assert vue(client, code, hote)["state"] == "revelation"
    assert score(client, code, hote, "Camille") == attendu


def test_critere_10_pas_de_reponse_vaut_0(client: TestClient, clock: Clock) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    clock.now += 15.01
    vu = vue(client, code, invite)
    assert vu["state"] == "revelation"
    assert [p["score"] for p in vu["players"]] == [0, 0]


def test_critere_10_les_points_s_additionnent_d_une_question_a_l_autre(
    client: TestClient, clock: Clock
) -> None:
    code, (hote,) = salle(client, "Camille")
    lancer(client, code, hote)
    repondre(client, code, hote)
    premier = score(client, code, hote, "Camille")
    clock.now += 4.5
    assert vue(client, code, hote)["state"] == "question"
    repondre(client, code, hote)
    assert 1000 < score(client, code, hote, "Camille") <= 2000
    assert score(client, code, hote, "Camille") > premier


# --- critère 11 : révélation et enchaînement ----------


def test_critere_11_la_bonne_reponse_s_affiche_apres_la_question(
    client: TestClient,
) -> None:
    code, (hote,) = salle(client, "Camille")
    lancer(client, code, hote)
    repondre(client, code, hote, juste=False)
    q = vue(client, code, hote)["question"]
    assert vue(client, code, hote)["state"] == "revelation"
    assert q["choices"][q["correct"]].startswith("Bonne")


def test_critere_11_la_question_se_ferme_quand_tous_ont_repondu(client: TestClient) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    repondre(client, code, hote)
    vu = vue(client, code, hote)
    assert vu["state"] == "question"
    assert vu["question"]["answered_count"] == 1
    repondre(client, code, invite, juste=False)
    assert vue(client, code, hote)["state"] == "revelation"


def test_critere_11_la_question_se_ferme_a_la_fin_du_chrono(
    client: TestClient, clock: Clock
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    repondre(client, code, hote)
    clock.now += 14
    assert vue(client, code, invite)["state"] == "question"
    clock.now += 1.5
    vu = vue(client, code, invite)
    assert vu["state"] == "revelation"
    assert vu["question"]["correct"] is not None


def test_critere_11_la_question_suivante_arrive_apres_la_revelation(
    client: TestClient, clock: Clock
) -> None:
    code, (hote,) = salle(client, "Camille")
    lancer(client, code, hote)
    premiere = vue(client, code, hote)["question"]["index"]
    repondre(client, code, hote)
    clock.now += 3
    assert vue(client, code, hote)["state"] == "revelation"
    clock.now += 2
    vu = vue(client, code, hote)
    assert vu["state"] == "question"
    assert vu["question"]["index"] == premiere + 1
    assert vu["question"]["correct"] is None
    assert vu["question"]["my_choice"] is None
    assert vu["question"]["answered_count"] == 0


def test_critere_11_apres_la_derniere_question_le_classement_s_affiche(
    client: TestClient, clock: Clock
) -> None:
    code, jetons = salle(client, "Camille", "Yanis")
    lancer(client, code, jetons[0], count=5)
    positions = jouer_tout(client, clock, code, jetons, [True, False])
    assert len(positions) == 5
    vu = vue(client, code, jetons[1])
    assert vu["state"] == "classement"
    assert vu["question"] is None
    assert vu["ranking"] == [
        {"rank": 1, "pseudo": "Camille", "score": vu["ranking"][0]["score"]},
        {"rank": 2, "pseudo": "Yanis", "score": 0},
    ]
    assert vu["ranking"][0]["score"] >= 5 * 500


# --- critère 18 : pas de triche ----------


def test_critere_18_pendant_la_question_l_api_ne_donne_pas_la_bonne_reponse(
    client: TestClient,
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    for jeton in (hote, invite):
        assert vue(client, code, jeton)["question"]["correct"] is None
    r = repondre(client, code, hote)
    assert r.json() == {"locked": True}
    vu = vue(client, code, invite)
    assert vu["question"]["correct"] is None
    assert [p["score"] for p in vu["players"]] == [0, 0]
    assert vue(client, code, hote)["question"]["correct"] is None


def test_critere_18_la_reponse_du_lancement_ne_donne_pas_la_bonne_reponse(
    client: TestClient,
) -> None:
    code, (hote,) = salle(client, "Camille")
    r = lancer(client, code, hote)
    assert r.json()["question"]["correct"] is None


# --- critère 20 : rechargement ----------


def test_critere_20_recharger_pendant_une_partie_rend_la_place_et_le_score(
    client: TestClient, clock: Clock
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    repondre(client, code, invite)
    repondre(client, code, hote, juste=False)
    avant = vue(client, code, invite)
    clock.now += 5
    apres = vue(client, code, invite)
    assert apres["state"] == "question"
    assert apres["me"] == {"pseudo": "Yanis", "host": False}
    assert score(client, code, invite, "Yanis") == avant["players"][1]["score"] > 0


# --- critère 23 : quitter pendant la partie ----------


def test_critere_23_un_joueur_qui_quitte_n_arrete_pas_la_partie(client: TestClient) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    r = client.post(f"/api/rooms/{code}/leave", headers=auth(invite))
    assert r.status_code == 204
    vu = vue(client, code, hote)
    assert vu["state"] == "question"
    assert [p["pseudo"] for p in vu["players"]] == ["Camille"]


def test_critere_23_la_question_se_ferme_quand_le_dernier_a_repondre_est_le_present(
    client: TestClient,
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    repondre(client, code, hote)
    assert vue(client, code, hote)["state"] == "question"
    client.post(f"/api/rooms/{code}/leave", headers=auth(invite))
    assert vue(client, code, hote)["state"] == "revelation"


# --- entrée, relance, classement ----------


def test_critere_3_entrer_pendant_la_question_ou_la_revelation_donne_partie_en_cours(
    client: TestClient,
) -> None:
    code, (hote, _) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    r = client.post(f"/api/rooms/{code}/join", json={"pseudo": "Nora"})
    assert (r.status_code, r.json()["detail"]) == (409, "Partie en cours")
    repondre(client, code, hote)
    repondre(client, code, _)
    assert vue(client, code, hote)["state"] == "revelation"
    r = client.post(f"/api/rooms/{code}/join", json={"pseudo": "Nora"})
    assert (r.status_code, r.json()["detail"]) == (409, "Partie en cours")


def test_critere_3_entrer_pendant_la_generation_donne_partie_en_cours(
    db_path: Path, clock: Clock
) -> None:
    espion = Espion(bloque=True)
    client = fabrique(clock, espion)
    code, (hote,) = salle(client, "Camille")
    with ThreadPoolExecutor(1) as pool:
        futur = pool.submit(lancer, client, code, hote)
        assert espion.entre.wait(10)
        r = client.post(f"/api/rooms/{code}/join", json={"pseudo": "Nora"})
        espion.libere.set()
        futur.result(timeout=20)
    assert (r.status_code, r.json()["detail"]) == (409, "Partie en cours")


def test_critere_3_entrer_pendant_le_classement_est_permis_et_le_joueur_joue_la_relance(
    client: TestClient, clock: Clock
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    jouer_tout(client, clock, code, [hote, invite], [True, False])
    assert vue(client, code, hote)["state"] == "classement"
    r = client.post(f"/api/rooms/{code}/join", json={"pseudo": "Nora"})
    assert r.status_code == 200
    assert [p["pseudo"] for p in vue(client, code, hote)["players"]] == ["Camille", "Yanis", "Nora"]
    assert lancer(client, code, hote).status_code == 200
    assert repondre(client, code, r.json()["token"]).status_code == 200


def test_critere_5_la_relance_remet_les_scores_a_zero_et_genere_de_nouvelles_questions(
    client: TestClient, clock: Clock, espion: Espion
) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    jouer_tout(client, clock, code, [hote, invite], [True, True])
    assert score(client, code, hote, "Camille") > 0
    r = lancer(client, code, hote, count=10, theme="histoire")
    assert r.status_code == 200
    assert len(espion.appels) == 2
    assert espion.appels[1][1] == 10
    vu = vue(client, code, invite)
    assert vu["state"] == "question"
    assert vu["question"]["total"] == 10
    assert vu["question"]["index"] == 0
    assert [p["score"] for p in vu["players"]] == [0, 0]
    assert vu["ranking"] is None


def test_critere_5_un_non_hote_ne_peut_pas_relancer(client: TestClient, clock: Clock) -> None:
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    lancer(client, code, hote)
    jouer_tout(client, clock, code, [hote, invite], [True, False])
    assert lancer(client, code, invite).status_code == 403
    assert vue(client, code, hote)["state"] == "classement"


def test_critere_11_le_classement_donne_le_meme_rang_aux_ex_aequo(
    client: TestClient, clock: Clock
) -> None:
    code, jetons = salle(client, "Camille", "Yanis", "Nora")
    lancer(client, code, jetons[0], count=5)
    jouer_tout(client, clock, code, jetons, [True, True, False])
    ranking = vue(client, code, jetons[2])["ranking"]
    assert [(r["rank"], r["pseudo"]) for r in ranking] == [
        (1, "Camille"),
        (1, "Yanis"),
        (3, "Nora"),
    ]
    assert ranking[0]["score"] == ranking[1]["score"] > 0
    assert ranking[2]["score"] == 0
    assert vue(client, code, jetons[0])["ranking"] == ranking


# --- C11 : génération figée ----------


def test_critere_7_un_salon_fige_en_generation_revient_a_l_attente_apres_90_s(
    db_path: Path, clock: Clock
) -> None:
    espion = Espion(bloque=True)
    client = fabrique(clock, espion)
    code, (hote, invite) = salle(client, "Camille", "Yanis")
    with ThreadPoolExecutor(1) as pool:
        futur = pool.submit(lancer, client, code, hote)
        assert espion.entre.wait(10)
        assert vue(client, code, invite)["state"] == "generation"
        clock.now += 91
        vu = vue(client, code, invite)
        espion.libere.set()
        futur.result(timeout=20)
    assert vu["state"] == "attente"
    assert isinstance(vu["message"], str)
    assert vu["message"]


# --- mineurs de 01 : pseudo, plafond de salons, purge ----------


@pytest.mark.parametrize("pseudo", ["‮camille", "Cam​ille", "​", "Ca\x07mille", "a\x00"])
def test_critere_3_un_pseudo_invisible_ou_de_controle_est_refuse_en_creation(
    client: TestClient, pseudo: str
) -> None:
    """C21 : caractère Cc ou Cf, ou clé vide -> 422 lisible."""
    r = client.post("/api/rooms", json={"pseudo": pseudo})
    assert r.status_code == 422
    assert r.json()["detail"] == "Pseudo invalide"


@pytest.mark.parametrize("pseudo", ["‮camille", "Cam​ille", "​", "Ca\x07mille"])
def test_critere_3_un_pseudo_invisible_ou_de_controle_est_refuse_a_l_entree(
    client: TestClient, pseudo: str
) -> None:
    code, (hote,) = salle(client, "Nora")
    r = client.post(f"/api/rooms/{code}/join", json={"pseudo": pseudo})
    assert r.status_code == 422
    assert r.json()["detail"] == "Pseudo invalide"
    assert len(vue(client, code, hote)["players"]) == 1


def _remplir(db_path: Path, clock: Clock, n: int) -> None:
    with sqlite3.connect(db_path) as connection:
        connection.executemany(
            "INSERT INTO rooms (code, created_at) VALUES (?, ?)",
            [(f"FILL{i:04d}", clock.now) for i in range(n)],
        )


def test_critere_19_au_plafond_de_500_salons_vivants_la_creation_donne_503(
    client: TestClient, clock: Clock, db_path: Path
) -> None:
    """C19 : 499 salons + 1 créé = 500 ; le suivant est refusé, puis la purge rouvre la porte."""
    _remplir(db_path, clock, 499)
    assert client.post("/api/rooms", json={"pseudo": "Camille"}).status_code == 201
    r = client.post("/api/rooms", json={"pseudo": "Yanis"})
    assert r.status_code == 503
    assert r.json()["detail"] == "Trop de salons, réessayez plus tard"
    clock.now += DAY + 120
    assert client.post("/api/rooms", json={"pseudo": "Nora"}).status_code == 201


def test_critere_19_la_purge_a_lieu_au_plus_une_fois_par_minute(
    client: TestClient, clock: Clock, db_path: Path
) -> None:
    """C20 : un salon expiré reste en base jusqu'à la purge suivante, mais est inaccessible."""

    def salons() -> int:
        with sqlite3.connect(db_path) as connection:
            return int(connection.execute("SELECT COUNT(*) FROM rooms").fetchone()[0])

    premier = client.post("/api/rooms", json={"pseudo": "Camille"}).json()
    clock.now += DAY - 10
    client.post("/api/rooms", json={"pseudo": "Yanis"})  # purge : rien d'expiré
    clock.now += 30
    client.post("/api/rooms", json={"pseudo": "Nora"})  # purge sautée : 30 s seulement
    assert salons() == 3
    r = client.get(f"/api/rooms/{premier['code']}", headers=auth(premier["token"]))
    assert r.status_code == 404
    clock.now += 70
    client.post("/api/rooms", json={"pseudo": "Léo"})  # purge faite
    assert salons() == 3
