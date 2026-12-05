# Journal des changements

## 2026-12-05 — qltur-g : quiz multijoueur

- Salons sans compte (code de 6 caractères, 4 joueurs, pseudo unique, hôte déduit de l'ordre d'entrée).
- Partie : questions de 15 s, score de 500 à 1000 points, révélation, classement identique pour tous, relance par l'hôte.
- Génération des questions par Haiku (générateur factice sans clé), thème libre avec vérification de conformité.
- Plafonds de coût par jour et par salon, réglés dans `.env` (`QUIZ_*`, `ANTHROPIC_API_KEY`).
- Front React mobile-first : polling, reprise de session, clavier 1 à 4, `prefers-reduced-motion`.
- Changements d'architecture : `docs/architecture.md` décrit le code livré.
