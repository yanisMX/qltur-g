"""Ticket 02 : contrat d'imports du cœur pur (F-006) et rendu sans HTML brut (C22).

Seam : lecture de la source par `ast` / fichiers de `web/src`. Aucun import du code testé.
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "qltur_g"
INTERDITS = {"sqlite3", "fastapi", "starlette", "anthropic", "httpx", "os", "time", "socket"}


def _modules_importes(path: Path) -> set[str]:
    arbre = ast.parse(path.read_text(encoding="utf-8"))
    trouves: set[str] = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            trouves |= {alias.name.split(".")[0] for alias in noeud.names}
        elif isinstance(noeud, ast.ImportFrom) and noeud.module and noeud.level == 0:
            trouves.add(noeud.module.split(".")[0])
    return trouves


@pytest.mark.parametrize("nom", ["salon", "partie", "questions"])
def test_critere_6_le_coeur_pur_n_importe_ni_reseau_ni_base_ni_horloge(nom: str) -> None:
    """F-006 : salon.py, partie.py et questions.py existent et restent sans entrée-sortie."""
    fichier = SRC / f"{nom}.py"
    assert fichier.is_file(), f"{fichier} manque"
    assert _modules_importes(fichier) & INTERDITS == set()


def test_critere_22_aucun_dangerously_set_inner_html_dans_le_front() -> None:
    """C22 : tout texte du serveur s'affiche comme texte React."""
    sources = [
        p
        for p in (ROOT / "web" / "src").rglob("*")
        if p.suffix in {".ts", ".tsx"} and ".test." not in p.name
    ]
    assert sources
    for source in sources:
        assert "dangerouslySetInnerHTML" not in source.read_text(encoding="utf-8"), source
