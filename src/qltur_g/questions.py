"""Cœur pur des questions : types et validation, partagés par les générateurs."""

import re
import unicodedata
from dataclasses import dataclass

from qltur_g.salon import Refus

DRAPEAU = re.compile(r"^[\U0001F1E6-\U0001F1FF]{2}$")


class EchecGeneration(Exception):
    """Toute panne de génération ; le message est générique."""


@dataclass(frozen=True)
class Propose:
    cle: str


@dataclass(frozen=True)
class Libre:
    texte: str


Theme = Propose | Libre


@dataclass(frozen=True)
class Question:
    texte: str
    choix: tuple[str, str, str, str]
    correct: int
    drapeau: str | None


def normaliser_theme_libre(brut: str) -> str:
    """Thème libre : NFKC, 1 à 60 caractères, sans Cc ni Cf. Lève `Refus` (422)."""
    texte = unicodedata.normalize("NFKC", brut).strip()
    if not texte or len(texte) > 60 or any(unicodedata.category(c) in ("Cc", "Cf") for c in texte):
        raise Refus("Thème invalide", 422)
    return texte


def valider(brut: object, nombre: int, drapeau_requis: bool = False) -> list[Question]:
    """Valide une liste de dicts {texte, choix, correct, drapeau} ; lève EchecGeneration."""
    if not isinstance(brut, list) or len(brut) != nombre:
        raise EchecGeneration("Questions invalides")
    resultat: list[Question] = []
    for item in brut:
        try:
            texte, choix, correct = item["texte"], item["choix"], item["correct"]
            drapeau = item.get("drapeau")
        except (TypeError, KeyError, AttributeError):
            raise EchecGeneration("Questions invalides") from None
        if (
            not isinstance(texte, str)
            or not 0 < len(texte.strip()) <= 200
            or not isinstance(choix, list | tuple)
            or len(choix) != 4
            or not all(isinstance(c, str) and 0 < len(c.strip()) <= 80 for c in choix)
            or len(set(choix)) != 4
            or type(correct) is not int
            or correct not in (0, 1, 2, 3)
            or (drapeau is None and drapeau_requis)
            or (drapeau is not None and not (isinstance(drapeau, str) and DRAPEAU.match(drapeau)))
        ):
            raise EchecGeneration("Questions invalides")
        resultat.append(Question(texte, (choix[0], choix[1], choix[2], choix[3]), correct, drapeau))
    return resultat
