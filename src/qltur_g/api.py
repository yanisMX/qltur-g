"""Application FastAPI : /health, puis le front construit (web/dist) sur la même origine."""

import hashlib
import secrets
import sqlite3
import time
import unicodedata
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from qltur_g.db import connect

WEB_DIST = Path(__file__).resolve().parents[2] / "web" / "dist"

ROOM_TTL = 24 * 3600
MAX_PLAYERS = 4
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans 0/O/1/I

SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms (
    code TEXT PRIMARY KEY, state TEXT NOT NULL DEFAULT 'attente', created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_code TEXT NOT NULL REFERENCES rooms(code) ON DELETE CASCADE,
    pseudo TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE, joined_at REAL NOT NULL,
    UNIQUE (room_code, pseudo));
"""


class Join(BaseModel):
    pseudo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=16)]


def _key(pseudo: str) -> str:
    """Clé de comparaison : NFKC, sans caractères invisibles (Cf), sans casse."""
    text = unicodedata.normalize("NFKC", pseudo)
    return "".join(c for c in text if unicodedata.category(c) != "Cf").casefold()


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _players(db: sqlite3.Connection, code: str) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT * FROM players WHERE room_code = ? ORDER BY joined_at, id", (code,)
    ).fetchall()


def _view(pseudo: str, host: bool) -> dict[str, Any]:
    return {"pseudo": pseudo, "host": host}


def create_app(clock: Callable[[], float] = time.time) -> FastAPI:
    app = FastAPI(title="qltur-g")
    with connect() as setup:
        setup.executescript(SCHEMA)

    def get_db() -> Iterator[sqlite3.Connection]:
        db = connect()
        db.execute("PRAGMA foreign_keys = ON")
        try:
            db.execute("DELETE FROM rooms WHERE created_at <= ?", (clock() - ROOM_TTL,))
            db.commit()
            yield db
            db.commit()
        finally:
            db.close()

    Db = Annotated[sqlite3.Connection, Depends(get_db)]

    def room_or_404(db: sqlite3.Connection, code: str) -> sqlite3.Row:
        room: sqlite3.Row | None = db.execute(
            "SELECT * FROM rooms WHERE code = ?", (code,)
        ).fetchone()
        if room is None:
            raise HTTPException(404, "Salon introuvable")
        return room

    def current_player(db: sqlite3.Connection, code: str, authorization: str | None) -> sqlite3.Row:
        room_or_404(db, code)
        token = (authorization or "").removeprefix("Bearer ").strip()
        player: sqlite3.Row | None = db.execute(
            "SELECT * FROM players WHERE room_code = ? AND token_hash = ?", (code, _hash(token))
        ).fetchone()
        if not token or player is None:
            raise HTTPException(401, "Jeton invalide")
        return player

    def add_player(db: sqlite3.Connection, code: str, pseudo: str) -> dict[str, Any]:
        token = secrets.token_urlsafe(32)
        first = not _players(db, code)
        db.execute(
            "INSERT INTO players (room_code, pseudo, token_hash, joined_at) VALUES (?, ?, ?, ?)",
            (code, pseudo, _hash(token), clock()),
        )
        return {"code": code, "token": token, **_view(pseudo, first)}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/rooms", status_code=201)
    def create_room(body: Join, db: Db) -> dict[str, Any]:
        db.execute("BEGIN IMMEDIATE")  # verrou d'écriture avant de lire : pas de course
        while True:
            code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
            if db.execute("SELECT 1 FROM rooms WHERE code = ?", (code,)).fetchone() is None:
                break
        db.execute("INSERT INTO rooms (code, created_at) VALUES (?, ?)", (code, clock()))
        return add_player(db, code, body.pseudo)

    @app.post("/api/rooms/{code}/join")
    def join_room(code: str, body: Join, db: Db) -> dict[str, Any]:
        db.execute("BEGIN IMMEDIATE")  # le comptage et l'insertion forment un bloc
        room = room_or_404(db, code)
        if room["state"] != "attente":
            raise HTTPException(409, "Partie en cours")
        players = _players(db, code)
        if len(players) >= MAX_PLAYERS:
            raise HTTPException(409, "Salon complet")
        if any(_key(p["pseudo"]) == _key(body.pseudo) for p in players):
            raise HTTPException(409, "Pseudo déjà pris")
        return add_player(db, code, body.pseudo)

    @app.get("/api/rooms/{code}")
    def room_state(
        code: str, db: Db, authorization: Annotated[str | None, Header()] = None
    ) -> dict[str, Any]:
        me = current_player(db, code, authorization)
        players = _players(db, code)
        views = [_view(p["pseudo"], i == 0) for i, p in enumerate(players)]
        mine = next(v for v in views if v["pseudo"] == me["pseudo"])
        return {
            "code": code,
            "state": room_or_404(db, code)["state"],
            "me": mine,
            "players": views,
        }

    @app.post("/api/rooms/{code}/leave", status_code=204)
    def leave_room(
        code: str, db: Db, authorization: Annotated[str | None, Header()] = None
    ) -> Response:
        me = current_player(db, code, authorization)
        db.execute("DELETE FROM players WHERE id = ?", (me["id"],))
        if not _players(db, code):
            db.execute("DELETE FROM rooms WHERE code = ?", (code,))
        return Response(status_code=204)

    # Le front en dernier : les routes de l'API restent prioritaires.
    if WEB_DIST.is_dir():
        app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
    return app


app = create_app()
