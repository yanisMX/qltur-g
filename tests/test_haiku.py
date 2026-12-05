"""Ticket 04 : réglages et générateur Haiku (critères 7, 8, 17, 18).

Seam : `GenerateurHaiku(client_double, reglages)` ; le double enregistre les appels, aucun réseau.
"""

import importlib
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from qltur_g.questions import EchecGeneration, Propose

CLE = "sk-ant-SENTINELLE-0123456789"
RACINE = Path(__file__).resolve().parents[1]


def httpx() -> Any:
    return importlib.import_module("httpx2")


def anthropic() -> Any:
    return importlib.import_module("anthropic")


def haiku() -> Any:
    return importlib.import_module("qltur_g.generateur_haiku")


def config() -> Any:
    return importlib.import_module("qltur_g.config")


def reglages(**env: str) -> Any:
    return config().Reglages.depuis_env({"ANTHROPIC_API_KEY": CLE, **env})


def question(i: int = 0, **sur: Any) -> dict[str, Any]:
    q: dict[str, Any] = {
        "texte": f"Question {i} ?",
        "choix": [f"a{i}", f"b{i}", f"c{i}", f"d{i}"],
        "correct": i % 4,
        "drapeau": None,
    }
    return q | sur


def reponse(questions: list[Any], stop: str = "end_turn") -> Any:
    texte = json.dumps({"questions": questions})
    return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=texte)])


class Client:
    """Double de `anthropic.Anthropic` : `messages.create` rend ou lève ce qu'on a préparé."""

    def __init__(self, sortie: Any) -> None:
        self.sortie = sortie
        self.appels: list[dict[str, Any]] = []
        self.messages = self

    def create(self, **kwargs: Any) -> Any:
        self.appels.append(kwargs)
        if isinstance(self.sortie, BaseException):
            raise self.sortie
        return self.sortie


def generer(sortie: Any, nombre: int = 5, **env: str) -> Any:
    client = Client(sortie)
    return haiku().GenerateurHaiku(client, reglages(**env)).generer(Propose("histoire"), nombre)


def erreurs_sdk() -> list[Exception]:
    sdk = anthropic()
    req = httpx().Request("POST", "https://api.anthropic.com/v1/messages")
    msg = f"echo {CLE}"
    return [
        sdk.APITimeoutError(request=req),
        sdk.APIConnectionError(message=msg, request=req),
        sdk.RateLimitError(msg, response=httpx().Response(429, request=req), body=None),
        sdk.APIStatusError(msg, response=httpx().Response(500, request=req), body=None),
        sdk.APIError(msg, request=req, body=None),
    ]


def test_critere_7_cinq_questions_francaises_4_choix_une_bonne_reponse() -> None:
    sortie = reponse([question(i) for i in range(5)])
    questions = generer(sortie)
    assert len(questions) == 5
    for i, q in enumerate(questions):
        assert len(q.choix) == 4
        assert len(set(q.choix)) == 4
        assert q.correct == i % 4


def test_critere_7_l_appel_utilise_le_modele_les_jetons_et_la_sortie_json_des_reglages() -> None:
    client = Client(reponse([question(i) for i in range(5)]))
    gen = haiku().GenerateurHaiku(client, reglages())
    gen.generer(Propose("histoire"), 5)
    (appel,) = client.appels
    assert appel["model"] == "claude-haiku-5-5"
    assert appel["max_tokens"] == 4096
    assert appel["output_config"]["format"]["type"] == "json_schema"
    assert "français" in str(appel["system"]).lower()
    demande = str(appel["messages"]).lower()
    assert "histoire" in demande
    assert "5" in demande


def test_critere_17_modele_et_jetons_viennent_des_reglages() -> None:
    client = Client(reponse([question(i) for i in range(5)]))
    r = reglages(QUIZ_MODEL="autre-modele", QUIZ_MAX_TOKENS="1000")
    haiku().GenerateurHaiku(client, r).generer(Propose("culture"), 5)
    assert client.appels[0]["model"] == "autre-modele"
    assert client.appels[0]["max_tokens"] == 1000


def test_critere_7_les_drapeaux_valides_passent() -> None:
    sortie = reponse([question(i, drapeau="\U0001f1ef\U0001f1f5") for i in range(5)])
    assert all(q.drapeau == "\U0001f1ef\U0001f1f5" for q in generer(sortie))


DEFAUTS: list[Any] = [
    question(0, texte=""),
    question(0, texte="x" * 201),
    question(0, choix=["a", "a", "b", "c"]),
    question(0, choix=["a", "b", "c", "x" * 81]),
    question(0, choix=["a", "b", "c"]),
    question(0, correct=4),
    question(0, correct=True),
    question(0, drapeau="JP"),
]


@pytest.mark.parametrize("defaut", DEFAUTS)
def test_critere_8_c13_une_question_defectueuse_leve_echec_generation(defaut: Any) -> None:
    with pytest.raises(EchecGeneration):
        generer(reponse([defaut, *[question(i) for i in range(1, 5)]]))


def test_critere_8_c13_mauvais_nombre_de_questions() -> None:
    with pytest.raises(EchecGeneration):
        generer(reponse([question(i) for i in range(4)]))


@pytest.mark.parametrize("texte", ["pas du json", "", '{"questions": "non"}', "[]", "null"])
def test_critere_8_c13_json_invalide_leve_echec_generation(texte: str) -> None:
    sortie = SimpleNamespace(
        stop_reason="end_turn", content=[SimpleNamespace(type="text", text=texte)]
    )
    with pytest.raises(EchecGeneration):
        generer(sortie)


def test_critere_8_c13_reponse_sans_bloc_de_texte_leve_echec_generation() -> None:
    with pytest.raises(EchecGeneration):
        generer(SimpleNamespace(stop_reason="end_turn", content=[]))


class ContenuInterdit:
    @property
    def content(self) -> Any:
        raise AssertionError("le contenu ne doit pas être lu")


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_critere_8_c14_stop_reason_refuse_et_contenu_non_lu(stop: str) -> None:
    sortie = ContenuInterdit()
    sortie.stop_reason = stop  # type: ignore[attr-defined]
    with pytest.raises(EchecGeneration):
        generer(sortie)


def test_critere_8_c14_un_stop_reason_refusal_avec_json_valide_reste_un_echec() -> None:
    with pytest.raises(EchecGeneration):
        generer(reponse([question(i) for i in range(5)], stop="refusal"))


@pytest.mark.parametrize("i", range(5))
def test_critere_8_c12_chaque_erreur_du_sdk_devient_echec_generation_sans_la_cle(i: int) -> None:
    with pytest.raises(EchecGeneration) as exc:
        generer(erreurs_sdk()[i])
    assert CLE not in str(exc.value)
    assert CLE not in repr(exc.value)


def test_critere_18_c17_la_fabrique_de_production_fixe_timeout_30_et_une_reprise(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vus: dict[str, Any] = {}

    def espion(**kwargs: Any) -> str:
        vus.update(kwargs)
        return "client"

    monkeypatch.setattr(anthropic(), "Anthropic", espion)
    assert haiku().creer_client(reglages()) == "client"
    assert vus["timeout"] == 30
    assert vus["max_retries"] == 1
    assert vus["api_key"] == CLE


def test_critere_17_valeurs_par_defaut() -> None:
    r = config().Reglages.depuis_env({})
    assert not r.api_key
    assert r.model == "claude-haiku-5-5"
    assert r.max_tokens == 4096
    assert r.daily_cap == 200
    assert r.room_cap == 20


def test_critere_17_chaque_variable_se_regle() -> None:
    r = reglages(QUIZ_MODEL="m", QUIZ_MAX_TOKENS="2000", QUIZ_DAILY_CAP="7", QUIZ_ROOM_CAP="3")
    assert (r.api_key, r.model, r.max_tokens, r.daily_cap, r.room_cap) == (CLE, "m", 2000, 7, 3)


@pytest.mark.parametrize(
    ("nom", "valeur", "attendu"),
    [
        ("QUIZ_MAX_TOKENS", "99999", 8192),
        ("QUIZ_MAX_TOKENS", "8192", 8192),
        ("QUIZ_MAX_TOKENS", "0", 4096),
        ("QUIZ_MAX_TOKENS", "-5", 4096),
        ("QUIZ_MAX_TOKENS", "abc", 4096),
        ("QUIZ_DAILY_CAP", "0", 200),
        ("QUIZ_DAILY_CAP", "-1", 200),
        ("QUIZ_DAILY_CAP", "x", 200),
        ("QUIZ_ROOM_CAP", "0", 20),
        ("QUIZ_ROOM_CAP", "-3", 20),
        ("QUIZ_ROOM_CAP", "1.5", 20),
    ],
)
def test_critere_17_c18_valeurs_hors_bornes_bornees_ou_par_defaut(
    nom: str, valeur: str, attendu: int
) -> None:
    r = reglages(**{nom: valeur})
    champ = {"QUIZ_MAX_TOKENS": "max_tokens", "QUIZ_DAILY_CAP": "daily_cap"}.get(nom, "room_cap")
    assert getattr(r, champ) == attendu


def test_critere_18_c12_repr_et_str_masquent_la_cle() -> None:
    r = reglages()
    assert CLE not in repr(r)
    assert CLE not in str(r)


@pytest.mark.parametrize(
    "nom", ["QUIZ_MODEL", "QUIZ_MAX_TOKENS", "QUIZ_DAILY_CAP", "QUIZ_ROOM_CAP"]
)
def test_critere_17_les_variables_sont_documentees_dans_env_example(nom: str) -> None:
    texte = (RACINE / ".env.example").read_text()
    assert re.search(rf"^{nom}=", texte, re.MULTILINE)


def test_critere_18_c12_aucun_fichier_du_front_ne_cite_la_cle_ni_une_variable_vite() -> None:
    for chemin in (RACINE / "web" / "src").rglob("*"):
        if chemin.is_file() and chemin.suffix in {".ts", ".tsx", ".css", ".html"}:
            assert "ANTHROPIC" not in chemin.read_text(), chemin
