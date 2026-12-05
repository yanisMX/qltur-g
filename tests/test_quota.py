"""Ticket 04 : quota, retour à l'attente et clé par l'API HTTP (critères 7, 8, 16, 17, 18).

Seam : `TestClient(create_app(...))` avec un générateur espion ou un client Anthropic double.
"""

import importlib
import json
import random
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from qltur_g.generateur import GenerateurFactice
from qltur_g.questions import EchecGeneration, Propose, Question

CLE = "sk-ant-SENTINELLE-0123456789"
LIMITE = "Limite atteinte, revenez demain"
ECHEC = "La génération a échoué, réessayez."
RACINE = Path(__file__).resolve().parents[1]


class Clock:
    def __init__(self, now: float = 1_800_000_000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class Espion:
    """Générateur espion : compte les appels et peut échouer."""

    def __init__(self, exc: BaseException | None = None) -> None:
        self.appels = 0
        self.exc = exc

    def generer(self, theme: Propose, nombre: int) -> list[Question]:
        self.appels += 1
        if self.exc is not None:
            raise self.exc
        return GenerateurFactice().generer(theme, nombre)

    def verifier_theme(self, texte: str) -> Any:
        raise AssertionError("non utilisé")


def httpx() -> Any:
    return importlib.import_module("httpx2")


def reglages(**env: str) -> Any:
    cfg: Any = importlib.import_module("qltur_g.config")
    return cfg.Reglages.depuis_env({"ANTHROPIC_API_KEY": CLE, **env})


def appli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, clock: Clock, **kw: Any) -> TestClient:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    create_app: Any = importlib.import_module("qltur_g.api").create_app
    return TestClient(create_app(clock=clock, rng=random.Random(5), **kw))


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def salon(client: TestClient, pseudo: str = "Camille") -> tuple[str, str]:
    r = client.post("/api/rooms", json={"pseudo": pseudo})
    assert r.status_code == 201
    return r.json()["code"], r.json()["token"]


def lancer(client: TestClient, code: str, token: str) -> Any:
    return client.post(
        f"/api/rooms/{code}/start", json={"theme": "culture", "count": 5}, headers=auth(token)
    )


def etat(client: TestClient, code: str, token: str) -> dict[str, Any]:
    r = client.get(f"/api/rooms/{code}", headers=auth(token))
    assert r.status_code == 200
    body: dict[str, Any] = r.json()
    return body


def test_critere_16_plafond_du_jour_atteint_429_et_haiku_non_appele(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    espion = Espion()
    client = appli(
        tmp_path, monkeypatch, Clock(), generateur=espion, reglages=reglages(QUIZ_DAILY_CAP="2")
    )
    salons = [salon(client, f"Joueur{i}") for i in range(3)]
    assert lancer(client, *salons[0]).status_code == 200
    assert lancer(client, *salons[1]).status_code == 200
    r = lancer(client, *salons[2])
    assert r.status_code == 429
    assert r.json()["detail"] == LIMITE
    assert espion.appels == 2
    assert etat(client, *salons[2])["state"] == "attente"


def test_critere_16_plafond_du_salon_atteint_429_et_haiku_non_appele(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    espion = Espion(EchecGeneration("x"))
    client = appli(
        tmp_path,
        monkeypatch,
        Clock(),
        generateur=espion,
        reglages=reglages(QUIZ_ROOM_CAP="1", QUIZ_DAILY_CAP="100"),
    )
    code, token = salon(client)
    assert lancer(client, code, token).status_code == 502  # un échec consomme le quota
    r = lancer(client, code, token)
    assert r.status_code == 429
    assert r.json()["detail"] == LIMITE
    assert espion.appels == 1
    # le plafond est par salon : un autre salon peut lancer
    autre = salon(client, "Autre")
    assert lancer(client, *autre).status_code == 502
    assert espion.appels == 2


def test_critere_16_le_plafond_du_salon_ne_se_remet_pas_a_zero_le_lendemain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Le salon vit 24 h : partir à 23:59:50 UTC et passer au jour suivant 20 s plus tard.
    clock = Clock(datetime(2027, 1, 15, 23, 59, 50, tzinfo=UTC).timestamp())
    espion = Espion(EchecGeneration("x"))
    client = appli(
        tmp_path,
        monkeypatch,
        clock,
        generateur=espion,
        reglages=reglages(QUIZ_ROOM_CAP="1", QUIZ_DAILY_CAP="100"),
    )
    code, token = salon(client)
    assert lancer(client, code, token).status_code == 502
    clock.now += 20
    assert lancer(client, code, token).status_code == 429
    assert espion.appels == 1


def test_critere_16_le_plafond_du_jour_se_remet_a_zero_a_minuit_utc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    veille = datetime(2027, 1, 15, 23, 59, 50, tzinfo=UTC).timestamp()
    clock = Clock(veille)
    espion = Espion()
    client = appli(
        tmp_path, monkeypatch, clock, generateur=espion, reglages=reglages(QUIZ_DAILY_CAP="1")
    )
    a, b = salon(client, "A"), salon(client, "B")
    assert lancer(client, *a).status_code == 200
    assert lancer(client, *b).status_code == 429
    clock.now += 20  # 00:00:10 UTC, jour suivant
    assert lancer(client, *b).status_code == 200
    assert espion.appels == 2


def test_critere_16_le_plafond_du_jour_tient_dans_la_meme_journee_utc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    matin = datetime(2027, 1, 15, 0, 0, 5, tzinfo=UTC).timestamp()
    clock = Clock(matin)
    espion = Espion()
    client = appli(
        tmp_path, monkeypatch, clock, generateur=espion, reglages=reglages(QUIZ_DAILY_CAP="1")
    )
    a, b = salon(client, "A"), salon(client, "B")
    assert lancer(client, *a).status_code == 200
    clock.now += 23 * 3600  # 23:00:05 UTC, même jour
    assert lancer(client, *b).status_code == 429
    assert espion.appels == 1


def test_critere_17_les_plafonds_se_lisent_dans_l_environnement_sans_reglages_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QUIZ_DAILY_CAP", "1")
    espion = Espion()
    client = appli(tmp_path, monkeypatch, Clock(), generateur=espion)
    a, b = salon(client, "A"), salon(client, "B")
    assert lancer(client, *a).status_code == 200
    assert lancer(client, *b).status_code == 429


def test_critere_17_le_plafond_du_salon_se_lit_dans_l_environnement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QUIZ_ROOM_CAP", "1")
    espion = Espion(EchecGeneration("x"))
    client = appli(tmp_path, monkeypatch, Clock(), generateur=espion)
    code, token = salon(client)
    assert lancer(client, code, token).status_code == 502
    assert lancer(client, code, token).status_code == 429


@pytest.mark.parametrize("exc", [EchecGeneration("x"), RuntimeError("boum"), ValueError(CLE)])
def test_critere_8_toute_exception_du_generateur_ramene_a_l_attente_et_l_hote_relance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exc: Exception
) -> None:
    espion = Espion(exc)
    client = appli(tmp_path, monkeypatch, Clock(), generateur=espion, reglages=reglages())
    code, token = salon(client)
    r = lancer(client, code, token)
    assert r.status_code == 502
    assert r.json()["detail"] == ECHEC
    assert CLE not in r.text
    e = etat(client, code, token)
    assert e["state"] == "attente"
    assert e["message"] == ECHEC
    assert CLE not in json.dumps(e)
    espion.exc = None  # l'hôte relance
    assert lancer(client, code, token).json()["state"] == "question"


def client_double(sortie: Any) -> Any:
    class C:
        def __init__(self) -> None:
            self.messages = self

        def create(self, **_: Any) -> Any:
            if isinstance(sortie, BaseException):
                raise sortie
            return sortie

    return C()


def sortie_ok(nombre: int = 5) -> Any:
    qs = [
        {"texte": f"Q{i} ?", "choix": ["a", "b", "c", "d"], "correct": 2, "drapeau": None}
        for i in range(nombre)
    ]
    texte = json.dumps({"questions": qs})
    return SimpleNamespace(
        stop_reason="end_turn", content=[SimpleNamespace(type="text", text=texte)]
    )


@pytest.mark.parametrize(
    "sortie",
    [
        SimpleNamespace(stop_reason="max_tokens", content=[]),
        SimpleNamespace(stop_reason="refusal", content=[]),
        SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="{")]),
    ],
)
def test_critere_8_haiku_en_echec_par_l_api_502_puis_relance_reussie(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sortie: Any
) -> None:
    haiku: Any = importlib.import_module("qltur_g.generateur_haiku")
    r = reglages()
    mauvais = haiku.GenerateurHaiku(client_double(sortie), r)
    client = appli(tmp_path, monkeypatch, Clock(), generateur=mauvais, reglages=r)
    code, token = salon(client)
    assert lancer(client, code, token).status_code == 502
    assert etat(client, code, token)["state"] == "attente"
    bon = haiku.GenerateurHaiku(client_double(sortie_ok()), r)
    client2 = appli(tmp_path, monkeypatch, Clock(), generateur=bon, reglages=r)
    assert client2.get(f"/api/rooms/{code}", headers=auth(token)).json()["state"] == "attente"
    assert lancer(client2, code, token).json()["state"] == "question"


def test_critere_7_avec_une_cle_et_sans_generateur_l_application_appelle_haiku(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sdk: Any = importlib.import_module("anthropic")
    appels: list[dict[str, Any]] = []
    double = client_double(sortie_ok())
    original = double.create

    def create(**kw: Any) -> Any:
        appels.append(kw)
        return original(**kw)

    double.create = create
    monkeypatch.setattr(sdk, "Anthropic", lambda **_: double)
    monkeypatch.setenv("ANTHROPIC_API_KEY", CLE)
    client = appli(tmp_path, monkeypatch, Clock())
    code, token = salon(client)
    r = lancer(client, code, token)
    assert r.status_code == 200
    assert len(appels) == 1
    assert appels[0]["model"] == "claude-haiku-5-5"
    q = r.json()["question"]
    assert q["total"] == 5
    assert len(q["choices"]) == 4
    assert CLE not in r.text


def test_critere_7_sans_cle_l_application_garde_le_generateur_factice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client = appli(tmp_path, monkeypatch, Clock())
    code, token = salon(client)
    assert lancer(client, code, token).json()["question"]["text"]


def test_critere_18_c12_aucune_reponse_de_l_api_ne_contient_la_cle(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    haiku: Any = importlib.import_module("qltur_g.generateur_haiku")
    sdk: Any = importlib.import_module("anthropic")
    req = httpx().Request("POST", "https://api.anthropic.com/v1/messages")
    erreurs = [
        sdk.APITimeoutError(request=req),
        sdk.RateLimitError(CLE, response=httpx().Response(429, request=req), body={"k": CLE}),
        sdk.APIStatusError(CLE, response=httpx().Response(500, request=req), body=CLE),
        sdk.APIError(CLE, request=req, body=CLE),
    ]
    r = reglages()
    for erreur in erreurs:
        gen = haiku.GenerateurHaiku(client_double(erreur), r)
        client = appli(tmp_path, monkeypatch, Clock(), generateur=gen, reglages=r)
        code, token = salon(client)
        rep = lancer(client, code, token)
        assert rep.status_code == 502
        assert CLE not in rep.text
        assert CLE not in client.get(f"/api/rooms/{code}", headers=auth(token)).text
        assert CLE not in json.dumps(client.get("/openapi.json").json())
        assert CLE not in client.get("/").text
        for chemin in ("/.env", "/data.db", "/.env.example"):
            assert CLE.encode() not in client.get(chemin).content


def test_reprise_02_lire_l_etat_ne_prend_pas_le_verrou_d_ecriture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Revues 02 : un GET sans transition due ne doit pas attendre un autre écrivain."""
    client = appli(tmp_path, monkeypatch, Clock(), generateur=Espion())
    code, token = salon(client)
    assert lancer(client, code, token).status_code == 200
    autre = sqlite3.connect(tmp_path / "t.db", timeout=0.1, isolation_level=None)
    try:
        autre.execute("BEGIN IMMEDIATE")  # un écrivain tient le verrou
        assert etat(client, code, token)["state"] == "question"
    finally:
        autre.execute("ROLLBACK")
        autre.close()
