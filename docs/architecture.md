# Architecture du projet

Status: draft

Document court, lu au démarrage par chaque agent. Il décrit le système **tel qu'il est** ; l'intégrateur y reporte les changements de chaque fonctionnalité au merge. Le détail et le modèle de menaces complet de qltur-g sont dans `docs/features/qltur-g/architecture.md`.

## Vue d'ensemble

qltur-g est un quiz de culture générale multijoueur, sans compte, pour 2 à 4 joueurs sur téléphone. Un joueur crée un salon (code de 6 caractères) et devient hôte. Les autres entrent avec le code et un pseudo. L'hôte choisit un thème (4 thèmes ou thème libre) et 5, 10 ou 15 questions. Haiku génère les questions. Chaque question a 4 choix et 15 s ; une bonne réponse vaut 500 à 1000 points selon la vitesse.

Une seule origine : FastAPI sert l'API JSON sous `/api` et le front React construit (`web/dist`). L'état vit dans SQLite (`DATABASE_PATH`). Les clients interrogent `GET /api/rooms/{code}` chaque seconde. Le serveur calcule seul les échéances, les scores et la bonne réponse.

```
navigateur (React) --HTTP JSON, Bearer jeton--> api.py (adaptateur HTTP)
                                                  |
                              cœur pur : salon.py, partie.py, questions.py
                                                  |
                  store.py + db.py (SQLite) <-----+-----> Generateur (factice | Haiku)
                                                                |
                                                      API Anthropic (clé serveur)
```

## Modules

Serveur (`src/qltur_g/`) :
- `salon.py` (pur) : code du salon, normalisation et clé du pseudo, règles d'entrée, déduction de l'hôte (le joueur entré le plus tôt), `Refus`, `Joueur`. Maximum 4 joueurs.
- `partie.py` (pur) : machine à états `attente → generation → question → revelation → … → classement`, `demarrer`, `avancer`, `repondre`, `points`, `vue`, `classement`. Toute fonction reçoit l'heure en paramètre.
- `questions.py` (pur) : types `Theme` et `Question`, `valider` (sortie du modèle), `normaliser_theme_libre`.
- `generateur.py` : Protocol `Generateur` (`generer`, `verifier_theme`), `GenerateurFactice` (sans clé, pour les tests et le développement), `EchecGeneration`.
- `generateur_haiku.py` : `GenerateurHaiku(client, reglages)` et `creer_client` (`timeout=30`, `max_retries=1`).
- `config.py` : `Reglages.depuis_env` (clé, modèle, `max_tokens` borné à 8192, plafonds). La clé ne sort que vers le client `anthropic`.
- `db.py`, `store.py` : seul code SQL. Schéma en `PRAGMA user_version = 3`, remise à zéro si la version est plus basse.
- `api.py` : `create_app(clock, generateur, reglages, rng)`. Routes : `POST /api/rooms`, `join`, `GET /api/rooms/{code}`, `leave`, `start`, `answer`, `GET /health`.

Front (`web/src/`) : `App.tsx` choisit la page selon `room.state` ; `useRoom.ts` (seul polling) ; `session.ts` (session dans `localStorage`) ; pages `Home`, `Room` (réglages de l'hôte, thème libre), `Game`, `Podium`.

## Invariants

- Le cœur (`salon.py`, `partie.py`, `questions.py`) n'importe ni SQL, ni HTTP, ni réseau, ni horloge. Contrôle : `tests/test_contrat_imports.py`.
- L'identité vient du jeton `Authorization: Bearer`, jamais du corps de requête. L'hôte se déduit de l'ordre d'entrée, côté serveur.
- La bonne réponse n'est pas dans la vue tant que la question est ouverte. Contrôle : tests API de la vue.
- Aucune clé Anthropic hors du serveur : aucune variable `VITE_*`, `EchecGeneration` au message générique, `__repr__` masqué. Contrôle : tests de `config` et du générateur, gitleaks dans `make check`.
- Aucun `dangerouslySetInnerHTML`, aucune `<img>` externe. Contrôle : test pytest qui cherche dans `web/src`.
- Le quota de parties et de vérifications est réservé avant tout appel au modèle.

## Flux

- Création et entrée : `POST /api/rooms`, puis `join` ; le polling affiche la liste des joueurs.
- Lancement : `/start` en trois temps. (1) Sous `BEGIN IMMEDIATE` : contrôle de l'hôte et de l'état, thème libre, réservation du quota, état `generation`. (2) Hors verrou : `verifier_theme` (thème libre) puis `generer`. (3) Sous verrou : `partie.demarrer`, ou retour à `attente` avec un message. Un salon en `generation` depuis plus de 90 s revient à `attente`.
- Partie : transitions paresseuses. Chaque lecture appelle `partie.avancer` et n'écrit que si l'état change. `/answer` rend `{locked: true}`.
- Fin : `classement`, l'hôte relance par `/start`, scores remis à 0.

## Données

SQLite, éphémère (salons purgés après 24 h, purge au plus une fois par minute). Tables : `rooms`, `players` (jeton stocké haché SHA-256), `questions`, `answers`, `quota_daily` (parties et vérifications par jour UTC). Le score se déduit des `answers`. Plafond de 500 salons vivants.

## Sécurité

Actifs : clé Anthropic, budget Anthropic, équité de la partie, jetons, affichage. Frontières : navigateur → API, thème libre → prompt, sortie du modèle → navigateurs, API → Anthropic. Protections C01 à C23 : voir `docs/features/qltur-g/architecture.md`, section « Menaces ». Les risques acceptés sont listés dans « Limites ».

## Tests

- pytest (244) : seam principal `TestClient(create_app(clock, generateur, reglages, rng))` ; générateur Haiku avec client double ; cœur pur ; contrat d'imports.
- Vitest (84) : `Room`, `Game`, `Podium`, `App`, avec `fetch` simulé.
- Commande : `make check` (ruff, mypy, typecheck web, gitleaks, pytest, Vitest). La CI exécute la même commande.

## Décisions

- Génération synchrone dans `/start`, en trois temps, plutôt qu'une tâche de fond.
- Transitions paresseuses, sans minuteur serveur.
- Hôte jamais stocké, déduit de l'ordre d'entrée.
- Migration par remise à zéro (`user_version`), car les données vivent 24 h.
- Contrat d'imports par test pytest, sans `import-linter`.

## Limites

Risques acceptés, notés aux revues :
- Jeton en `localStorage` ; C22 est la seule parade XSS, sans CSP.
- Pas de limite de débit par IP (`join`, création de salons, `/start`), pas de limite de taille de corps. Tout cela passerait par Caddy, dans un ticket `tooling`.
- Le plafond du jour peut être épuisé par n'importe qui jusqu'à minuit UTC ; le plafond par salon se contourne en recréant un salon.
- Le thème libre peut orienter le verdict de conformité ; la sortie passe par `questions.valider` et s'affiche en texte.
- Le motif de refus du modèle (`motif[:200]`) et les questions ne sont pas filtrés pour Cc et Cf.
- Un `/start` retient un thread pendant l'appel au modèle (jusqu'à environ 120 s dans le pire cas).
- Un joueur voit la question jusqu'à 1 s après les autres (polling).

Dette connue : le retour du quota à l'échec 429 de `/start` (C16) n'a pas de test d'API (mutation M4 de la revue finale).

## Journal

- 2026-12-05 | qltur-g | Salon, partie, générateur Haiku, quota, thème libre, front React. Détail : « Changements d'architecture » de `docs/features/qltur-g/architecture.md`.
