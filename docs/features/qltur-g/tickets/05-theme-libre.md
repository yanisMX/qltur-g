# 05: Thème libre avec vérification de conformité

Status: in-progress
Blocked by: 04
Spec stories: 10, 11
Security boundary: yes

## What to build
L'hôte peut écrire un thème libre (longueur bornée) au lieu d'un thème proposé. Avant toute génération, Haiku vérifie la conformité du thème et rend « accepté » ou « refusé » avec un motif. Le thème est passé au modèle comme une donnée délimitée, jamais comme une instruction, pour la vérification comme pour la génération.

## Acceptance criteria
- [ ] Critère spec 5 (thème libre) : seul l'hôte voit et remplit le champ de thème libre.
- [ ] Critère spec 6 : un thème libre refusé par la vérification affiche un message de refus ; aucune partie ne démarre et aucune question n'est générée.
- [ ] Un thème libre accepté lance une partie dont les questions portent sur ce thème.
- [ ] Un thème libre trop long ou vide est refusé par l'API avant tout appel au modèle.

## Seams under test
- Interface du générateur (`vérifier_thème`), avec un double du client `anthropic`.
- API HTTP pour le refus et la longueur.

## Notes
Une vérification refusée ne consomme pas de quota de partie. Plafond des vérifications (C16) : `quota_daily.checks` limité à `QUIZ_DAILY_CAP × 3`, sans nouvelle variable d'environnement ; plafond atteint → 429 et aucun appel. Protection C15 de l'architecture. Repris de la revue 03-1 : au classement, si le thème courant est `libre`, le champ de thème libre est prérempli depuis `settings.custom_theme` et « Relancer » envoie `custom_theme`. Remettre aussi le marqueur « vous » de la maquette validée sur la ligne du joueur au classement, hors de la comparaison du test du critère 15. Repris de la revue 04-1 (critère 12) : pour le thème `drapeaux`, le message envoyé à Haiku demande un `drapeau` en emoji pour chaque question, et une question « drapeaux » sans drapeau donne `EchecGeneration`.
