"""Cœur pur du salon : code, pseudo, entrée, hôte. Aucune entrée-sortie."""

import random
import unicodedata
from dataclasses import dataclass

MAX_PLAYERS = 4
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans 0/O/1/I


class Refus(Exception):
    """Un refus que l'adaptateur HTTP rend tel quel (`status`, `message` en texte clair)."""

    def __init__(self, message: str, status: int = 409) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


@dataclass(frozen=True)
class Joueur:
    id: int
    pseudo: str
    joined_at: float


def nouveau_code(rng: random.Random) -> str:
    return "".join(rng.choice(CODE_ALPHABET) for _ in range(6))


def normaliser_pseudo(brut: str) -> str:
    pseudo = unicodedata.normalize("NFKC", brut).strip()
    if (
        not pseudo
        or len(pseudo) > 16
        or any(unicodedata.category(c) in ("Cc", "Cf") for c in pseudo)
    ):
        raise Refus("Pseudo invalide", 422)
    return pseudo


def cle_pseudo(pseudo: str) -> str:
    """Clé de comparaison : NFKC, sans caractères invisibles (Cf), sans casse."""
    text = unicodedata.normalize("NFKC", pseudo)
    return "".join(c for c in text if unicodedata.category(c) != "Cf").strip().casefold()


def verifier_entree(etat: str, joueurs: list[Joueur], pseudo: str) -> None:
    if etat not in ("attente", "classement"):
        raise Refus("Partie en cours")
    if len(joueurs) >= MAX_PLAYERS:
        raise Refus("Salon complet")
    if any(cle_pseudo(j.pseudo) == cle_pseudo(pseudo) for j in joueurs):
        raise Refus("Pseudo déjà pris")


def hote(joueurs: list[Joueur]) -> Joueur:
    return min(joueurs, key=lambda j: (j.joined_at, j.id))
