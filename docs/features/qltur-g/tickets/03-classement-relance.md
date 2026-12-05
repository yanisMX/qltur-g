# 03: Classement final et relance par l'hôte

Status: in-progress
Blocked by: 02
Spec stories: 24, 25, 26, 27, 38
Security boundary: no

## What to build
La fin de partie : un classement commun (pseudos, scores, rangs), révélé rang par rang avec le gagnant en dernier, dans le halo ambre de la Direction visuelle. L'hôte relance une partie avec les mêmes joueurs, et peut changer le thème ou le nombre de questions. Les autres joueurs attendent sur le classement.

## Acceptance criteria
- [ ] Critère spec 13 : en fin de partie, tous les appareils affichent le même classement (pseudos, scores, rangs) avec une animation de révélation qui respecte `prefers-reduced-motion`.
- [ ] Critère spec 14 : depuis le classement, l'hôte relance avec les mêmes joueurs (même thème ou un autre) ; les non-hôtes voient « En attente de l'hôte ».
- [ ] Critère spec 15 : deux joueurs jouent une partie complète, voient le même classement, puis l'hôte relance une nouvelle partie.
- [ ] Critère spec 26 : révélation du dernier au 2e, pause d'environ 1 s, puis le gagnant ; sans animation ni pause avec `prefers-reduced-motion`.

## Seams under test
- API HTTP (parcours complet à deux joueurs, générateur factice).
- Page classement (Vitest + Testing Library).

## Notes
Les scores repartent de 0 à la relance. Le côté serveur de la relance est livré au ticket 02 : ce ticket est un ticket front.
