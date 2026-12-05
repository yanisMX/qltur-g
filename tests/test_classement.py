"""Ticket 03 : parcours complet à deux joueurs par l'API (critères 13, 14, 15).

Seam : API HTTP, générateur factice (`GenerateurFactice`), horloge injectée.
"""

import importlib
import random
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient


class Clock:
    def __init__(self) -> None:
        self.now = 1_800_000_000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, clock: Clock) -> TestClient:
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "t.db"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    create_app: Any = importlib.import_module("qltur_g.api").create_app
    return TestClient(create_app(clock=clock, rng=random.Random(3)))


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def etat(client: TestClient, code: str, token: str) -> dict[str, Any]:
    r = client.get(f"/api/rooms/{code}", headers=auth(token))
    assert r.status_code == 200
    body: dict[str, Any] = r.json()
    return body


def repondre_bien_ou_mal(client: TestClient, code: str, token: str, bien: bool) -> None:
    """Le générateur factice ne dit pas où est la bonne réponse : on la lit à la révélation."""
    q = etat(client, code, token)["question"]
    choix = 0 if bien else 1
    r = client.post(
        f"/api/rooms/{code}/answer",
        json={"question": q["index"], "choice": choix},
        headers=auth(token),
    )
    assert r.status_code == 200


def jouer(client: TestClient, clock: Clock, code: str, hote: str, invite: str) -> None:
    while etat(client, code, hote)["state"] == "question":
        repondre_bien_ou_mal(client, code, hote, True)
        repondre_bien_ou_mal(client, code, invite, False)
        assert etat(client, code, hote)["state"] == "revelation"
        clock.now += 5


def test_critere_15_partie_complete_a_deux_meme_classement_puis_relance(
    client: TestClient, clock: Clock
) -> None:
    r = client.post("/api/rooms", json={"pseudo": "Camille"})
    code, hote = r.json()["code"], r.json()["token"]
    invite = client.post(f"/api/rooms/{code}/join", json={"pseudo": "Yanis"}).json()["token"]
    assert (
        client.post(
            f"/api/rooms/{code}/start",
            json={"theme": "drapeaux", "count": 5},
            headers=auth(hote),
        ).status_code
        == 200
    )
    jouer(client, clock, code, hote, invite)
    vu_hote, vu_invite = etat(client, code, hote), etat(client, code, invite)
    assert vu_hote["state"] == vu_invite["state"] == "classement"
    assert vu_hote["ranking"] == vu_invite["ranking"]
    assert [r["pseudo"] for r in vu_hote["ranking"]] == ["Camille", "Yanis"] or {
        r["pseudo"] for r in vu_hote["ranking"]
    } == {"Camille", "Yanis"}
    relance = client.post(
        f"/api/rooms/{code}/start", json={"theme": "histoire", "count": 10}, headers=auth(hote)
    )
    assert relance.status_code == 200
    neuf = etat(client, code, invite)
    assert neuf["state"] == "question"
    assert neuf["question"]["total"] == 10
    assert neuf["ranking"] is None
    assert [p["score"] for p in neuf["players"]] == [0, 0]


def test_critere_14_un_non_hote_ne_relance_pas_depuis_le_classement(
    client: TestClient, clock: Clock
) -> None:
    r = client.post("/api/rooms", json={"pseudo": "Camille"})
    code, hote = r.json()["code"], r.json()["token"]
    invite = client.post(f"/api/rooms/{code}/join", json={"pseudo": "Yanis"}).json()["token"]
    client.post(
        f"/api/rooms/{code}/start", json={"theme": "culture", "count": 5}, headers=auth(hote)
    )
    jouer(client, clock, code, hote, invite)
    r2 = client.post(
        f"/api/rooms/{code}/start", json={"theme": "culture", "count": 5}, headers=auth(invite)
    )
    assert r2.status_code == 403
    assert etat(client, code, hote)["state"] == "classement"
