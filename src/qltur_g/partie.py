"""Cœur pur de la partie : machine à états, score, vue. Aucune lecture d'horloge."""

import random
from dataclasses import dataclass, replace
from typing import Any

from qltur_g.questions import Question
from qltur_g.salon import Joueur, Refus, hote

DUREE_S = 15
REVELATION_S = 4


@dataclass(frozen=True)
class Reponse:
    idx: int
    joueur: int
    choix: int
    at: float
    points: int


@dataclass(frozen=True)
class EtatPartie:
    etat: str  # question | revelation | classement
    questions: tuple[Question, ...]  # choix déjà mélangés
    index: int
    ouverte_a: float
    fermee_a: float | None
    reponses: tuple[Reponse, ...]


def points(juste: bool, ecoule: float) -> int:
    if not juste or ecoule > DUREE_S:
        return 0
    return round(1000 - 500 * ecoule / DUREE_S)


def demarrer(questions: list[Question], maintenant: float, rng: random.Random) -> EtatPartie:
    melangees = []
    for q in questions:
        ordre = list(range(4))
        rng.shuffle(ordre)
        choix = (q.choix[ordre[0]], q.choix[ordre[1]], q.choix[ordre[2]], q.choix[ordre[3]])
        melangees.append(Question(q.texte, choix, ordre.index(q.correct), q.drapeau))
    return EtatPartie("question", tuple(melangees), 0, maintenant, None, ())


def avancer(etat: EtatPartie, maintenant: float, nb_joueurs: int) -> EtatPartie:
    """Applique les transitions dues ; rappelée au même instant, elle ne change rien."""
    while True:
        if etat.etat == "question":
            repondu = sum(r.idx == etat.index for r in etat.reponses)
            if maintenant > etat.ouverte_a + DUREE_S:
                etat = replace(etat, etat="revelation", fermee_a=etat.ouverte_a + DUREE_S)
            elif repondu >= nb_joueurs:
                etat = replace(etat, etat="revelation", fermee_a=maintenant)
            else:
                return etat
        elif etat.etat == "revelation" and etat.fermee_a is not None:
            suite = etat.fermee_a + REVELATION_S
            if maintenant < suite:
                return etat
            if etat.index + 1 < len(etat.questions):
                etat = replace(
                    etat, etat="question", index=etat.index + 1, ouverte_a=suite, fermee_a=None
                )
            else:
                etat = replace(etat, etat="classement")
        else:
            return etat


def repondre(
    etat: EtatPartie, joueur_id: int, index_question: int, choix: int, maintenant: float
) -> tuple[EtatPartie, int]:
    if etat.etat != "question" or index_question != etat.index:
        raise Refus("Aucune question ouverte")
    if any(r.idx == etat.index and r.joueur == joueur_id for r in etat.reponses):
        raise Refus("Réponse déjà envoyée")
    ecoule = maintenant - etat.ouverte_a
    if ecoule > DUREE_S:
        raise Refus("Temps écoulé")
    gagne = points(choix == etat.questions[etat.index].correct, ecoule)
    reponse = Reponse(etat.index, joueur_id, choix, maintenant, gagne)
    return replace(etat, reponses=(*etat.reponses, reponse)), gagne


def _scores(etat: EtatPartie | None, joueurs: list[Joueur]) -> dict[int, int]:
    """Scores visibles : gelés pendant la question, la question en cours exclue."""
    total = {j.id: 0 for j in joueurs}
    if etat is None:
        return total
    limite = {"question": etat.index, "revelation": etat.index + 1}.get(
        etat.etat, len(etat.questions)
    )
    for r in etat.reponses:
        if r.idx < limite and r.joueur in total:
            total[r.joueur] += r.points
    return total


def vue(
    etat: EtatPartie | None, joueur_id: int, joueurs: list[Joueur], maintenant: float
) -> dict[str, Any]:
    """La seule sortie vers le client : players, question, ranking."""
    chef = hote(joueurs).id
    if etat is None:  # avant la partie : ni score ni réponse
        return {
            "players": [{"pseudo": j.pseudo, "host": j.id == chef} for j in joueurs],
            "question": None,
            "ranking": None,
        }
    scores = _scores(etat, joueurs)
    repondants = (
        {r.joueur for r in etat.reponses if r.idx == etat.index}
        if etat and etat.etat in ("question", "revelation")
        else set()
    )
    players: list[dict[str, Any]] = [
        {
            "pseudo": j.pseudo,
            "host": j.id == chef,
            "score": scores[j.id],
            "answered": j.id in repondants,
        }
        for j in joueurs
    ]
    question = None
    if etat and etat.etat in ("question", "revelation"):
        q = etat.questions[etat.index]
        ouverte = etat.etat == "question"
        restant = max(0.0, etat.ouverte_a + DUREE_S - maintenant) if ouverte else 0.0
        moi = next(
            (r.choix for r in etat.reponses if r.idx == etat.index and r.joueur == joueur_id), None
        )
        question = {
            "index": etat.index,
            "total": len(etat.questions),
            "text": q.texte,
            "choices": list(q.choix),
            "flag": q.drapeau,
            "remaining_ms": round(restant * 1000),
            "answered_count": len(repondants),
            "my_choice": moi,
            "correct": None if ouverte else q.correct,
        }
    ranking = None
    if etat and etat.etat == "classement":
        ordre = sorted(players, key=lambda p: -p["score"])
        ranking = [
            {
                "rank": 1 + sum(o["score"] > p["score"] for o in ordre),
                "pseudo": p["pseudo"],
                "score": p["score"],
            }
            for p in ordre
        ]
    return {"players": players, "question": question, "ranking": ranking}
