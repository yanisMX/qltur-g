"""Adaptateur Haiku : SDK anthropic, sortie JSON structurée, toute panne en EchecGeneration."""

import json
from typing import Any

import anthropic

from qltur_g.config import Reglages
from qltur_g.generateur import Verdict
from qltur_g.questions import EchecGeneration, Propose, Question, Theme, valider

_ECHEC = "Génération impossible"

_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "texte": {"type": "string"},
                    "choix": {"type": "array", "items": {"type": "string"}},
                    "correct": {"type": "integer"},
                    "drapeau": {"type": ["string", "null"]},
                },
                "required": ["texte", "choix", "correct", "drapeau"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}

_SYSTEM = (
    "Tu écris des questions de quiz en français. Chaque question a 4 choix distincts et une seule "
    "bonne réponse ; `correct` est l'index (0 à 3) de la bonne réponse. `drapeau` est l'emoji "
    "d'un drapeau pour une question sur un drapeau, sinon null."
)


def creer_client(reglages: Reglages) -> Any:
    return anthropic.Anthropic(api_key=reglages.api_key, timeout=30, max_retries=1)


class GenerateurHaiku:
    def __init__(self, client: Any, reglages: Reglages) -> None:
        self.client = client
        self.reglages = reglages

    def generer(self, theme: Theme, nombre: int) -> list[Question]:
        cle = theme.cle if isinstance(theme, Propose) else ""
        try:
            reponse = self.client.messages.create(
                model=self.reglages.model,
                max_tokens=self.reglages.max_tokens,
                system=_SYSTEM,
                messages=[
                    {"role": "user", "content": f"Écris {nombre} questions sur le thème : {cle}."}
                ],
                output_config={"format": {"type": "json_schema", "schema": _SCHEMA}},
            )
        except anthropic.APIError:  # sous-classes comprises : timeout, quota, statut, connexion
            raise EchecGeneration(_ECHEC) from None
        if reponse.stop_reason in ("refusal", "max_tokens"):  # avant de lire le contenu
            raise EchecGeneration(_ECHEC)
        try:
            texte = next(b.text for b in reponse.content if b.type == "text")
            brut = json.loads(texte)["questions"]
        except (StopIteration, ValueError, KeyError, TypeError):
            raise EchecGeneration(_ECHEC) from None
        return valider(brut, nombre)

    def verifier_theme(self, texte: str) -> Verdict:
        raise NotImplementedError  # ticket 05
