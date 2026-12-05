# 04: Générateur Haiku et quota de parties

Status: in-progress
Blocked by: 02
Spec stories: 14, 16, 28, 29, 30
Security boundary: yes

## What to build
L'implémentation réelle du générateur : SDK `anthropic` Python, modèle `claude-haiku-5-5` par défaut, sortie structurée JSON. Elle vérifie `stop_reason` (refus, `max_tokens`) avant de lire le contenu et valide chaque question. Le quota compte les parties générées par jour (UTC) et par salon, et il est lu avant tout appel. La configuration vient de `.env`. La clé ne quitte jamais le serveur.

## Acceptance criteria
- [ ] Critère spec 7 (Haiku) : une partie lancée avec le générateur Haiku démarre avec le nombre de questions choisi, en français, 4 choix et une seule bonne réponse.
- [ ] Critère spec 8 : si la génération échoue (erreur, refus, JSON invalide, `max_tokens`), le salon revient à l'attente avec un message ; l'hôte peut relancer.
- [ ] Critère spec 16 : plafond du jour ou du salon atteint → « Limite atteinte, revenez demain », et Haiku n'est pas appelé.
- [ ] Critère spec 17 : `QUIZ_MODEL`, `QUIZ_MAX_TOKENS`, `QUIZ_DAILY_CAP` et `QUIZ_ROOM_CAP` se règlent dans `.env` et sont documentés dans `.env.example`.
- [ ] Critère spec 18 (clé) : aucune réponse de l'API ni aucun fichier servi au navigateur ne contient la clé Anthropic.

## Seams under test
- Interface du générateur, avec un double du client `anthropic` (aucun appel réseau dans `make check`).
- API HTTP pour le quota et le retour à l'attente.

## Notes
Sans `ANTHROPIC_API_KEY`, le site garde le générateur factice. Erreurs SDK traitées du plus précis au plus général. Une génération qui échoue consomme le quota, car l'appel au modèle a coûté. Ajouter `anthropic` à `[project].dependencies` ne demande pas de ticket tooling (la garde ne protège que `[tool.*]`). Protections C12 à C14, C17 et C18 de l'architecture. Repris des revues 02-1, 02-2 et 02-security-1 : `/start` attrape toute exception du générateur (pas seulement `EchecGeneration`), ramène le salon en `attente` avec le message générique ; `GET /api/rooms/{code}` lit sans verrou et ne prend `BEGIN IMMEDIATE` que si `avancer` change l'état ou si la génération a expiré.
