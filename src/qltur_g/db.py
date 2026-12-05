"""Accès SQLite : un fichier, chemin donné par DATABASE_PATH (défaut : data.db)."""

from __future__ import annotations

import os
import sqlite3

VERSION = 3

SCHEMA = """
CREATE TABLE rooms (
    code TEXT PRIMARY KEY, state TEXT NOT NULL DEFAULT 'attente', created_at REAL NOT NULL,
    theme TEXT, custom_theme TEXT, question_count INTEGER, message TEXT,
    generation_started_at REAL, games_generated INTEGER NOT NULL DEFAULT 0,
    question_index INTEGER, question_opened_at REAL,
    question_closed_at REAL);
CREATE TABLE players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_code TEXT NOT NULL REFERENCES rooms(code) ON DELETE CASCADE,
    pseudo TEXT NOT NULL, pseudo_key TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE,
    joined_at REAL NOT NULL, UNIQUE (room_code, pseudo_key));
CREATE TABLE questions (
    room_code TEXT NOT NULL REFERENCES rooms(code) ON DELETE CASCADE, idx INTEGER NOT NULL,
    text TEXT NOT NULL, choices TEXT NOT NULL, correct INTEGER NOT NULL, flag TEXT,
    PRIMARY KEY (room_code, idx));
CREATE TABLE answers (
    room_code TEXT NOT NULL REFERENCES rooms(code) ON DELETE CASCADE, idx INTEGER NOT NULL,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    choice INTEGER NOT NULL, answered_at REAL NOT NULL, points INTEGER NOT NULL,
    PRIMARY KEY (player_id, idx));
CREATE TABLE quota_daily (
    day TEXT PRIMARY KEY, games INTEGER NOT NULL DEFAULT 0, checks INTEGER NOT NULL DEFAULT 0);
"""


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(os.environ.get("DATABASE_PATH", "data.db"))
    connection.row_factory = sqlite3.Row
    return connection


def initialiser(db: sqlite3.Connection) -> None:
    """Données éphémères (24 h) : une version plus ancienne est remise à zéro, sans migration."""
    db.execute("BEGIN IMMEDIATE")  # deux processus qui démarrent ensemble ne se marchent pas dessus
    if db.execute("PRAGMA user_version").fetchone()[0] < VERSION:
        for table in ("answers", "questions", "players", "rooms", "quota_daily"):
            db.execute(f"DROP TABLE IF EXISTS {table}")
        for statement in SCHEMA.split(";")[:-1]:
            db.execute(statement)
        db.execute(f"PRAGMA user_version = {VERSION}")
    db.commit()
