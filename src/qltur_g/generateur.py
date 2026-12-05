"""Seam du générateur de questions : le protocole et l'adaptateur factice."""

from dataclasses import dataclass
from typing import Protocol

from qltur_g.questions import Propose, Question, Theme


@dataclass(frozen=True)
class Accepte:
    pass


@dataclass(frozen=True)
class Refuse:
    motif: str


Verdict = Accepte | Refuse


class Generateur(Protocol):
    def generer(self, theme: Theme, nombre: int) -> list[Question]: ...  # lève EchecGeneration

    def verifier_theme(self, texte: str) -> Verdict: ...


# (question, bonne réponse, 3 mauvaises)
_FIXES: dict[str, list[tuple[str, str, tuple[str, str, str]]]] = {
    "culture": [
        ("Qui a peint la Joconde ?", "Léonard de Vinci", ("Michel-Ange", "Raphaël", "Botticelli")),
        ("Combien de joueurs a une équipe de football sur le terrain ?", "11", ("9", "10", "12")),
        ("Quel est le symbole chimique de l'or ?", "Au", ("Or", "Ag", "Go")),
        ("Qui a écrit « Les Misérables » ?", "Victor Hugo", ("Zola", "Balzac", "Flaubert")),
        ("Combien de cordes a une guitare classique ?", "6", ("4", "5", "7")),
    ],
    "geographie": [
        ("Quelle est la capitale de l'Australie ?", "Canberra", ("Sydney", "Melbourne", "Perth")),
        (
            "Quel est le plus long fleuve de France ?",
            "La Loire",
            ("La Seine", "Le Rhône", "La Garonne"),
        ),
        ("Sur quel continent se trouve l'Égypte ?", "Afrique", ("Asie", "Europe", "Amérique")),
        (
            "Quelle est la plus haute montagne du monde ?",
            "L'Everest",
            ("Le K2", "Le Mont Blanc", "Le Kilimandjaro"),
        ),
        (
            "Quel océan borde la côte ouest de la France ?",
            "L'Atlantique",
            ("Le Pacifique", "L'Indien", "L'Arctique"),
        ),
    ],
    "histoire": [
        ("En quelle année a eu lieu la Révolution française ?", "1789", ("1715", "1804", "1848")),
        (
            "Qui était le premier empereur des Français ?",
            "Napoléon Ier",
            ("Louis XIV", "Charlemagne", "Louis XVI"),
        ),
        (
            "Quelle guerre a duré de 1914 à 1918 ?",
            "La Première Guerre mondiale",
            ("La guerre de Cent Ans", "La Seconde Guerre mondiale", "La guerre de Crimée"),
        ),
        (
            "Quel mur est tombé en 1989 ?",
            "Le mur de Berlin",
            ("Le mur d'Hadrien", "La Grande Muraille", "Le mur de l'Atlantique"),
        ),
        (
            "Quelle reine d'Égypte est célèbre pour Jules César ?",
            "Cléopâtre",
            ("Néfertiti", "Hatchepsout", "Isis"),
        ),
    ],
}

_PAYS = [
    ("FR", "France"), ("JP", "Japon"), ("BR", "Brésil"), ("DE", "Allemagne"),
    ("IT", "Italie"), ("ES", "Espagne"), ("PT", "Portugal"), ("CA", "Canada"),
    ("US", "États-Unis"), ("GB", "Royaume-Uni"), ("MX", "Mexique"), ("IN", "Inde"),
    ("CN", "Chine"), ("KR", "Corée du Sud"), ("AR", "Argentine"), ("EG", "Égypte"),
]  # fmt: skip


def _emoji(iso: str) -> str:
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in iso)


class GenerateurFactice:
    """Questions françaises fixes, toujours valides ; sert aux tests et sans clé."""

    def generer(self, theme: Theme, nombre: int) -> list[Question]:
        cle = theme.cle if isinstance(theme, Propose) else "culture"
        if cle == "drapeaux":
            return [self._drapeau(i) for i in range(nombre)]
        pool = _FIXES.get(cle, _FIXES["culture"])
        resultat = []
        for i in range(nombre):
            texte, bonne, faux = pool[i % len(pool)]
            resultat.append(Question(texte, (bonne, *faux), 0, None))
        return resultat

    @staticmethod
    def _drapeau(i: int) -> Question:
        iso, nom = _PAYS[i % len(_PAYS)]
        faux = tuple(_PAYS[(i + k) % len(_PAYS)][1] for k in (1, 2, 3))
        return Question("Quel pays porte ce drapeau ?", (nom, *faux), 0, _emoji(iso))  # type: ignore[arg-type]

    def verifier_theme(self, texte: str) -> Verdict:
        return Refuse("Thème interdit") if "interdit" in texte.lower() else Accepte()
