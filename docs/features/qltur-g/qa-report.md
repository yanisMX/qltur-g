Status: pass

Les 26 critères d'acceptation passent. Les critères 1 à 11, 14, 15, 18, 20 et 23 ont été vérifiés en réel sur l'API. Les critères 12, 13, 16, 17, 19, 21, 22 et 24 à 26 reposent sur la suite de tests (pytest et Vitest), pas sur un navigateur piloté. Aucun fichier modifié.

**Non-régression**
- `make check` est vert.
  - Lint : ruff, mypy, typecheck web et gitleaks passent.
  - Tests : 244 pytest et 84 Vitest passent, 6 fichiers.
- `git status` : seul `docs/journal.md` est modifié, et il l'était avant mon passage.
- La revue `final-security.md` indique `Status: clean`.
- Aucun processus en arrière-plan : le serveur lancé pour les essais est arrêté.

**Essais réels sur l'API**
J'ai lancé uvicorn avec le générateur factice (sans clé) et une base temporaire, puis appelé l'API en HTTP.

| Critère | Verdict | Preuve |
|---|---|---|
| 1, 4 | pass | `POST /api/rooms` renvoie 201 avec un code de 6 caractères qui respecte `[A-HJ-NP-Z2-9]{6}` (NTRVCD, L9BB8X). Le créateur a `host: true`. Quatre joueurs entrent par appels successifs. |
| 2 | pass (partiel) | La liste des joueurs est cohérente via le polling. Le délai de 2 s n'est pas mesuré sur deux appareils. |
| 3 | pass | Code inconnu : 404 « Salon introuvable ». 5e joueur : 409 « Salon complet ». Pseudo `bob` face à `Bob` : 409 « Pseudo déjà pris ». Entrée pendant une partie : 409 « Partie en cours ». |
| 5 | pass | Un non-hôte reçoit 403 « Réservé à l'hôte » sur `/start`, au lancement comme à la relance. Un nombre de questions de 7 est refusé en 422 (seuls 5, 10 et 15 passent). Le front est couvert par les tests. |
| 6 | pass (tests) | Thème libre vide refusé avant tout appel. Le thème refusé par la vérification est couvert par `test_theme_libre.py`. |
| 7, 8 | pass | `/start` renvoie une question en français avec 4 choix et le nombre demandé. Le retour à l'attente après échec est couvert par les tests. |
| 9 | pass | `remaining_ms` vaut 15000 au départ. Une seconde réponse du même joueur est refusée : 409 « Réponse déjà envoyée ». Les réponses hors délai sont couvertes par les tests. |
| 10 | pass | Une bonne réponse immédiate donne 1000 points, une mauvaise 0. Deux parties complètes ont cumulé 997 puis 2989 points, ce qui est cohérent. |
| 11 | pass | Après la dernière réponse, l'état passe à `revelation` et `correct` est renseigné. La question suivante arrive d'elle-même (état `question`, index +1) puis le classement apparaît. |
| 14, 15 | pass | Partie complète à 2 joueurs, même classement des deux côtés (`same ranking True`). L'hôte relance avec un autre thème (200). Un non-hôte est refusé en 403. |
| 18 | pass | Pendant la question, `correct` reste null pour tous les joueurs. Aucune clé `sk-ant` dans `web/dist` ni dans `src`. `.env` est ignoré par Git. |
| 20 | pass | Le joueur retrouve sa place avec son jeton : l'état renvoie `me`, le pseudo et le score. Sans jeton, l'API répond 401. |
| 23 | pass | Quand l'hôte (Alice) quitte (204), Bob devient hôte : `me.host: true` et la liste des joueurs est mise à jour. |
| 12 | pass | Une question du thème drapeaux renvoie `flag: "🇫🇷"`, sans image externe. |

**Critères vérifiés par les suites de tests seulement**
- 13, 21, 22, 24, 25, 26 (animation, `prefers-reduced-motion`, 360 px et 44 px, partage, verrouillage, touches 1 à 4, pause avant le gagnant) : les 84 tests Vitest passent.
- 16, 17, 19 (plafonds, `.env`, purge à 24 h) : les tests `test_quota.py`, `test_salon.py` et `test_health.py` passent, et `.env.example` liste les 5 variables `QUIZ_*` et `ANTHROPIC_API_KEY`.

**Limites de cette vérification**
- Pas d'essai manuel sur navigateur ni sur téléphone.
- Pas d'appel réel à Haiku : le générateur factice a servi, comme le prévoit la spec.
- Le chronomètre réel de 15 s à expiration, le délai de synchro de 2 s et la pause d'environ 1 s du classement ne sont pas mesurés en réel.

**Questions ouvertes** : aucune.
