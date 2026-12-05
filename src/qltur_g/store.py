"""Adaptateur SQLite : le seul code qui contient du SQL des salons et des parties."""

import json
import sqlite3
from datetime import UTC, datetime

from qltur_g.config import Reglages
from qltur_g.partie import EtatPartie, Reponse
from qltur_g.questions import Question
from qltur_g.salon import Joueur

ROOM_TTL = 24 * 3600


def salon(db: sqlite3.Connection, code: str, maintenant: float) -> sqlite3.Row | None:
    """Le salon, ou None. Un salon expiré est supprimé à la lecture, même avant la purge."""
    room: sqlite3.Row | None = db.execute("SELECT * FROM rooms WHERE code = ?", (code,)).fetchone()
    if room is not None and room["created_at"] <= maintenant - ROOM_TTL:
        db.execute("DELETE FROM rooms WHERE code = ?", (code,))
        db.commit()
        return None
    return room


def purger(db: sqlite3.Connection, maintenant: float) -> None:
    db.execute("DELETE FROM rooms WHERE created_at <= ?", (maintenant - ROOM_TTL,))
    db.commit()


def vivants(db: sqlite3.Connection, maintenant: float) -> int:
    return int(
        db.execute(
            "SELECT COUNT(*) FROM rooms WHERE created_at > ?", (maintenant - ROOM_TTL,)
        ).fetchone()[0]
    )


def code_pris(db: sqlite3.Connection, code: str) -> bool:
    return db.execute("SELECT 1 FROM rooms WHERE code = ?", (code,)).fetchone() is not None


def creer_salon(db: sqlite3.Connection, code: str, maintenant: float) -> None:
    db.execute("INSERT INTO rooms (code, created_at) VALUES (?, ?)", (code, maintenant))


def joueurs(db: sqlite3.Connection, code: str) -> list[Joueur]:
    rows = db.execute(
        "SELECT id, pseudo, joined_at FROM players WHERE room_code = ? ORDER BY joined_at, id",
        (code,),
    )
    return [Joueur(r["id"], r["pseudo"], r["joined_at"]) for r in rows]


def joueur_par_jeton(db: sqlite3.Connection, code: str, token_hash: str) -> Joueur | None:
    r = db.execute(
        "SELECT id, pseudo, joined_at FROM players WHERE room_code = ? AND token_hash = ?",
        (code, token_hash),
    ).fetchone()
    return Joueur(r["id"], r["pseudo"], r["joined_at"]) if r else None


def ajouter_joueur(
    db: sqlite3.Connection, code: str, pseudo: str, cle: str, token_hash: str, maintenant: float
) -> None:
    db.execute(
        "INSERT INTO players (room_code, pseudo, pseudo_key, token_hash, joined_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (code, pseudo, cle, token_hash, maintenant),
    )


def retirer_joueur(db: sqlite3.Connection, code: str, joueur_id: int) -> None:
    db.execute("DELETE FROM players WHERE id = ?", (joueur_id,))
    if db.execute("SELECT 1 FROM players WHERE room_code = ?", (code,)).fetchone() is None:
        db.execute("DELETE FROM rooms WHERE code = ?", (code,))


def passer_en_generation(
    db: sqlite3.Connection,
    code: str,
    theme: str,
    nombre: int,
    maintenant: float,
    libre: str | None = None,
) -> None:
    db.execute(
        "UPDATE rooms SET state = 'generation', theme = ?, question_count = ?, custom_theme = ?,"
        " message = NULL, generation_started_at = ? WHERE code = ?",
        (theme, nombre, libre, maintenant, code),
    )


def retour_attente(db: sqlite3.Connection, code: str, message: str) -> None:
    db.execute("UPDATE rooms SET state = 'attente', message = ? WHERE code = ?", (message, code))


def partie(db: sqlite3.Connection, room: sqlite3.Row) -> EtatPartie | None:
    if room["state"] not in ("question", "revelation", "classement"):
        return None
    code = room["code"]
    questions = tuple(
        Question(r["text"], tuple(json.loads(r["choices"])), r["correct"], r["flag"])
        for r in db.execute("SELECT * FROM questions WHERE room_code = ? ORDER BY idx", (code,))
    )
    if not questions:
        return None
    reponses = tuple(
        Reponse(r["idx"], r["player_id"], r["choice"], r["answered_at"], r["points"])
        for r in db.execute("SELECT * FROM answers WHERE room_code = ?", (code,))
    )
    return EtatPartie(
        room["state"],
        questions,
        room["question_index"],
        room["question_opened_at"],
        room["question_closed_at"],
        reponses,
    )


def maj_etat(db: sqlite3.Connection, code: str, etat: EtatPartie) -> None:
    db.execute(
        "UPDATE rooms SET state = ?, question_index = ?, question_opened_at = ?,"
        " question_closed_at = ? WHERE code = ?",
        (etat.etat, etat.index, etat.ouverte_a, etat.fermee_a, code),
    )


def nouvelle_partie(db: sqlite3.Connection, code: str, etat: EtatPartie) -> None:
    """Remplace les questions et les réponses : une relance remet donc les scores à 0."""
    db.execute("DELETE FROM answers WHERE room_code = ?", (code,))
    db.execute("DELETE FROM questions WHERE room_code = ?", (code,))
    db.executemany(
        "INSERT INTO questions (room_code, idx, text, choices, correct, flag)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [
            (code, i, q.texte, json.dumps(q.choix), q.correct, q.drapeau)
            for i, q in enumerate(etat.questions)
        ],
    )
    maj_etat(db, code, etat)


def ajouter_reponse(db: sqlite3.Connection, code: str, r: Reponse) -> None:
    db.execute(
        "INSERT INTO answers (room_code, idx, player_id, choice, answered_at, points)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (code, r.idx, r.joueur, r.choix, r.at, r.points),
    )


def _jour(maintenant: float) -> str:
    return datetime.fromtimestamp(maintenant, UTC).strftime("%Y-%m-%d")


def rendre_generation(db: sqlite3.Connection, code: str, maintenant: float) -> None:
    """Rend la partie comptée par `reserver_generation` (un thème libre refusé n'en coûte pas)."""
    db.execute("UPDATE quota_daily SET games = games - 1 WHERE day = ?", (_jour(maintenant),))
    db.execute("UPDATE rooms SET games_generated = games_generated - 1 WHERE code = ?", (code,))


def reserver_verification(db: sqlite3.Connection, maintenant: float, reglages: Reglages) -> bool:
    """Compte une vérification de thème libre (C16) : au plus `daily_cap × 3` par jour UTC."""
    jour = _jour(maintenant)
    db.execute("INSERT OR IGNORE INTO quota_daily (day) VALUES (?)", (jour,))
    if db.execute("SELECT checks FROM quota_daily WHERE day = ?", (jour,)).fetchone()[0] >= (
        reglages.daily_cap * 3
    ):
        return False
    db.execute("UPDATE quota_daily SET checks = checks + 1 WHERE day = ?", (jour,))
    return True


def reserver_generation(
    db: sqlite3.Connection, code: str, maintenant: float, reglages: Reglages
) -> bool:
    """Compte une partie (jour UTC, salon) ; False si un plafond est atteint. Sous verrou."""
    jour = _jour(maintenant)
    db.execute("INSERT OR IGNORE INTO quota_daily (day) VALUES (?)", (jour,))
    du_jour = db.execute("SELECT games FROM quota_daily WHERE day = ?", (jour,)).fetchone()[0]
    du_salon = db.execute("SELECT games_generated FROM rooms WHERE code = ?", (code,)).fetchone()[0]
    if du_jour >= reglages.daily_cap or du_salon >= reglages.room_cap:
        return False
    db.execute("UPDATE quota_daily SET games = games + 1 WHERE day = ?", (jour,))
    db.execute("UPDATE rooms SET games_generated = games_generated + 1 WHERE code = ?", (code,))
    return True
