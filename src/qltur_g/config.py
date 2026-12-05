"""Réglages du site, lus dans l'environnement (.env)."""

from collections.abc import Mapping
from dataclasses import dataclass, field

MAX_TOKENS_PLAFOND = 8192


def _entier(env: Mapping[str, str], nom: str, defaut: int) -> int:
    try:
        valeur = int(env.get(nom, ""))
    except ValueError:
        return defaut
    return valeur if valeur > 0 else defaut


@dataclass(frozen=True)
class Reglages:
    api_key: str | None = field(default=None, repr=False)
    model: str = "claude-haiku-5-5"
    max_tokens: int = 4096
    daily_cap: int = 200
    room_cap: int = 20

    @classmethod
    def depuis_env(cls, env: Mapping[str, str]) -> "Reglages":
        return cls(
            api_key=env.get("ANTHROPIC_API_KEY") or None,
            model=env.get("QUIZ_MODEL") or cls.model,
            max_tokens=min(_entier(env, "QUIZ_MAX_TOKENS", cls.max_tokens), MAX_TOKENS_PLAFOND),
            daily_cap=_entier(env, "QUIZ_DAILY_CAP", cls.daily_cap),
            room_cap=_entier(env, "QUIZ_ROOM_CAP", cls.room_cap),
        )
