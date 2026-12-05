"""Ticket 01 : salon. Seam : API HTTP (TestClient), horloge injectée, base SQLite temporaire.

Contrat testé :
- POST /api/rooms {pseudo} -> 201 {code, token, pseudo, host}
- POST /api/rooms/{code}/join {pseudo} -> 200 (même corps) ; refus 404 ou 409 {detail}
- GET /api/rooms/{code} (en-tête Authorization: Bearer <jeton>) -> {code, state, me, players}
- POST /api/rooms/{code}/leave (même en-tête) -> 204
- `create_app(clock)` : `clock()` = heure en secondes ; table SQLite `rooms(code, state, ...)`.
"""

import importlib
import re
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

CODE_FORMAT = re.compile(r"^[A-HJ-NP-Z2-9]{6}$")
DAY = 24 * 3600


class Clock:
    def __init__(self) -> None:
        self.now = 1_800_000_000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    return path


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def client(db_path: Path, clock: Clock) -> TestClient:
    factory: Any = importlib.import_module("qltur_g.api").create_app
    return TestClient(factory(clock=clock))


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create(client: TestClient, pseudo: str = "Camille") -> dict[str, Any]:
    response = client.post("/api/rooms", json={"pseudo": pseudo})
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def join(client: TestClient, code: str, pseudo: str) -> Any:
    return client.post(f"/api/rooms/{code}/join", json={"pseudo": pseudo})


def state(client: TestClient, code: str, token: str) -> Any:
    return client.get(f"/api/rooms/{code}", headers=auth(token))


def room_count(db_path: Path) -> int:
    with sqlite3.connect(db_path) as connection:
        return int(connection.execute("SELECT COUNT(*) FROM rooms").fetchone()[0])


def test_critere_1_creer_un_salon_donne_un_code_lisible_et_un_hote(client: TestClient) -> None:
    room = create(client)
    assert CODE_FORMAT.match(room["code"])
    assert room["host"] is True
    seen = state(client, room["code"], room["token"]).json()
    assert seen["state"] == "attente"
    assert seen["players"] == [{"pseudo": "Camille", "host": True}]
    assert seen["me"] == {"pseudo": "Camille", "host": True}


def test_critere_1_les_codes_respectent_l_alphabet_et_sont_distincts(client: TestClient) -> None:
    codes = [create(client, f"J{i}")["code"] for i in range(30)]
    assert all(CODE_FORMAT.match(code) for code in codes)
    assert len(set(codes)) == 30


def test_critere_1_un_pseudo_vide_est_refuse(client: TestClient) -> None:
    assert client.post("/api/rooms", json={"pseudo": "  "}).status_code == 422


def test_critere_2_un_second_appareil_rejoint_et_les_deux_voient_deux_joueurs(
    client: TestClient,
) -> None:
    room = create(client)
    response = join(client, room["code"], "Yanis")
    assert response.status_code == 200
    guest = response.json()
    assert guest["host"] is False
    assert guest["token"] != room["token"]
    expected = [
        {"pseudo": "Camille", "host": True},
        {"pseudo": "Yanis", "host": False},
    ]
    for token in (room["token"], guest["token"]):
        assert state(client, room["code"], token).json()["players"] == expected


def test_critere_3_code_inconnu_donne_salon_introuvable(client: TestClient) -> None:
    response = join(client, "ABCDEF", "Yanis")
    assert response.status_code == 404
    assert response.json()["detail"] == "Salon introuvable"


def test_critere_3_cinquieme_joueur_voit_salon_complet(client: TestClient) -> None:
    room = create(client)
    for pseudo in ("Yanis", "Nora", "Léo"):
        assert join(client, room["code"], pseudo).status_code == 200
    response = join(client, room["code"], "Zoé")
    assert response.status_code == 409
    assert response.json()["detail"] == "Salon complet"


def test_critere_3_pseudo_deja_pris_est_refuse(client: TestClient) -> None:
    room = create(client)
    response = join(client, room["code"], "Camille")
    assert response.status_code == 409
    assert response.json()["detail"] == "Pseudo déjà pris"
    assert len(state(client, room["code"], room["token"]).json()["players"]) == 1


def test_critere_3_salon_en_partie_voit_partie_en_cours(client: TestClient, db_path: Path) -> None:
    room = create(client)
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE rooms SET state = 'question'")
    response = join(client, room["code"], "Yanis")
    assert response.status_code == 409
    assert response.json()["detail"] == "Partie en cours"


def test_critere_4_quatre_joueurs_sans_compte(client: TestClient) -> None:
    room = create(client)
    for pseudo in ("Yanis", "Nora", "Léo"):
        assert join(client, room["code"], pseudo).status_code == 200
    players = state(client, room["code"], room["token"]).json()["players"]
    assert [p["pseudo"] for p in players] == ["Camille", "Yanis", "Nora", "Léo"]


def test_critere_3_un_jeton_absent_ou_inconnu_est_refuse(client: TestClient) -> None:
    room = create(client)
    assert client.get(f"/api/rooms/{room['code']}").status_code == 401
    assert state(client, room["code"], "n-importe-quoi").status_code == 401


def test_critere_3_le_jeton_d_un_autre_salon_est_refuse(client: TestClient) -> None:
    first = create(client, "Camille")
    second = create(client, "Nora")
    assert state(client, first["code"], second["token"]).status_code == 401


def test_critere_20_le_jeton_rend_sa_place_au_joueur_apres_rechargement(
    client: TestClient,
) -> None:
    room = create(client)
    guest = join(client, room["code"], "Yanis").json()
    reloaded = state(client, room["code"], guest["token"]).json()
    assert reloaded["me"] == {"pseudo": "Yanis", "host": False}


def test_critere_3_le_jeton_n_est_pas_stocke_en_clair(client: TestClient, db_path: Path) -> None:
    room = create(client)
    guest = join(client, room["code"], "Yanis").json()
    with sqlite3.connect(db_path) as connection:
        dump = "\n".join(connection.iterdump())
    assert room["token"] not in dump
    assert guest["token"] not in dump


def test_critere_19_un_salon_de_plus_de_24h_est_inaccessible_et_supprime(
    client: TestClient, clock: Clock, db_path: Path
) -> None:
    room = create(client)
    clock.now += DAY - 1
    assert state(client, room["code"], room["token"]).status_code == 200
    clock.now += 2
    assert state(client, room["code"], room["token"]).status_code == 404
    assert join(client, room["code"], "Yanis").status_code == 404
    assert room_count(db_path) == 0


def test_critere_19_la_purge_supprime_aussi_les_salons_que_personne_ne_consulte(
    client: TestClient, clock: Clock, db_path: Path
) -> None:
    create(client, "Camille")
    clock.now += DAY + 1
    create(client, "Nora")
    assert room_count(db_path) == 1


def test_critere_23_quitter_retire_le_joueur(client: TestClient) -> None:
    room = create(client)
    guest = join(client, room["code"], "Yanis").json()
    assert (
        client.post(f"/api/rooms/{room['code']}/leave", headers=auth(guest["token"])).status_code
        == 204
    )
    players = state(client, room["code"], room["token"]).json()["players"]
    assert players == [{"pseudo": "Camille", "host": True}]
    assert state(client, room["code"], guest["token"]).status_code == 401


def test_critere_23_si_l_hote_quitte_le_plus_ancien_devient_hote(
    client: TestClient, clock: Clock
) -> None:
    room = create(client, "Camille")
    clock.now += 1
    second = join(client, room["code"], "Yanis").json()
    clock.now += 1
    third = join(client, room["code"], "Nora").json()
    assert (
        client.post(f"/api/rooms/{room['code']}/leave", headers=auth(room["token"])).status_code
        == 204
    )
    seen = state(client, room["code"], third["token"]).json()
    assert seen["players"] == [
        {"pseudo": "Yanis", "host": True},
        {"pseudo": "Nora", "host": False},
    ]
    assert state(client, room["code"], second["token"]).json()["me"]["host"] is True


def test_critere_23_un_salon_vide_est_supprime(client: TestClient, db_path: Path) -> None:
    room = create(client)
    assert (
        client.post(f"/api/rooms/{room['code']}/leave", headers=auth(room["token"])).status_code
        == 204
    )
    assert room_count(db_path) == 0
    assert join(client, room["code"], "Yanis").status_code == 404


def test_critere_23_quitter_sans_jeton_est_refuse(client: TestClient) -> None:
    room = create(client)
    assert client.post(f"/api/rooms/{room['code']}/leave").status_code == 401
    assert len(state(client, room["code"], room["token"]).json()["players"]) == 1


def _joins_simultanes(client: TestClient, code: str, pseudos: list[str]) -> list[Any]:
    barrier = threading.Barrier(len(pseudos))

    def join(pseudo: str) -> Any:
        barrier.wait()
        return client.post(f"/api/rooms/{code}/join", json={"pseudo": pseudo})

    with ThreadPoolExecutor(max_workers=len(pseudos)) as pool:
        return list(pool.map(join, pseudos))


def test_critere_3_joins_simultanes_ne_depassent_pas_4_joueurs(client: TestClient) -> None:
    host = create(client)
    responses = _joins_simultanes(client, host["code"], [f"Joueur{i}" for i in range(8)])
    codes = sorted(r.status_code for r in responses)
    assert codes == [200] * 3 + [409] * 5
    assert all(r.json()["detail"] == "Salon complet" for r in responses if r.status_code == 409)
    state = client.get(f"/api/rooms/{host['code']}", headers=auth(host["token"])).json()
    assert len(state["players"]) == 4


def test_critere_3_joins_simultanes_au_meme_pseudo_ne_creent_qu_une_entree(
    client: TestClient,
) -> None:
    host = create(client)
    responses = _joins_simultanes(client, host["code"], ["Louise"] * 6)
    assert sorted(r.status_code for r in responses) == [200] + [409] * 5
    state = client.get(f"/api/rooms/{host['code']}", headers=auth(host["token"])).json()
    assert sorted(p["pseudo"] for p in state["players"]) == ["Camille", "Louise"]


@pytest.mark.parametrize("second", ["camille", "CAMILLE", "Camille​", "Cam­ille", "Ｃamille"])
def test_critere_3_pseudo_pris_sans_casse_ni_caracteres_invisibles(
    client: TestClient, second: str
) -> None:
    host = create(client)
    response = client.post(f"/api/rooms/{host['code']}/join", json={"pseudo": second})
    assert response.status_code == 409
    assert response.json()["detail"] == "Pseudo déjà pris"
