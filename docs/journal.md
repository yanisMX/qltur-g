# Journal du projet

Format : date heure | outil/modèle | ticket | phase | action | état

- 2026-12-05 10:48 | claude-code/claude-opus-5-5 | qltur-g/mockup | mockup | next : maquette | en cours
- 2026-12-05 10:50 | claude-code/claude-opus-5-5 | qltur-g/mockup | mockup | advance accepté | validation
- 2026-12-05 10:50 | claude-code/claude-opus-5-5 | -/- | - | note : Maquette : polices Bricolage Grotesque et Inter non embarquées (police de repli dans les captures). Ajout via @fontsource à traiter dans le ticket 01, sans ticket d'outillage séparé, pour rester à 5 tickets. | -
- 2026-12-05 10:57 | claude-code/claude-opus-5-5 | -/- | - | note : Maquette refusée par l'utilisateur (trop chargée). Direction visuelle de la spec mise à jour : épurée, mobile first, choix adaptés à la taille de l'écran. Pas de commande pour rouvrir la maquette : nouveau passage du développeur, puis advance mockup. | -
- 2026-12-05 11:17 | claude-code/claude-opus-5-5 | qltur-g/- | - | note : Passe de design Impeccable hors passage (session de l'usine). Critique 19/40 enregistrée dans .impeccable/critique/. Corrigés : polices @fontsource (Bricolage, Inter), plateau éclairé (classe .stage, data-light dim/normal/flare), barre de chrono bord à bord qui vire au corail sous 5 s, état « réponse verrouillée » avant révélation, blocs A–D et touches 1–4, drapeau en grand, juste/faux avec icône et libellé, classement révélé du 4e au 2e puis pause puis gagnant dans un halo, bouton Relancer après la révélation, vue invité (?vue=invite), Inviter et copie du code, lien Quitter. Fichiers : web/src (index.css, main.tsx, mock.ts, pages/*), web/package.json. Captures shots/ régénérées : elles sont la référence visuelle. | -
- 2026-12-05 11:17 | claude-code/claude-opus-5-5 | qltur-g/- | - | note : À savoir pour le prochain agent : ces changements de web/src ne sont pas commités et se mêlent à des changements non commités trouvés dans Home.tsx (passage développeur de maquette en cours ?). Vérifier avant factory next. Les nouveautés (Inviter, Quitter, réponse verrouillée, vue invité, touches 1–4, pause avant le gagnant) ne sont pas encore dans la spec ni dans les tickets 01–03. Findings P2/P3 restants : voir le snapshot de critique. | -
- 2026-12-05 11:17 | claude-code/claude-opus-5-5 | qltur-g/- | - | note : Règle ajoutée à AGENTS.md (point 6) : tout travail hors passage se note au journal avec factory log. | -
- 2026-12-05 11:18 | claude-code/claude-opus-5-5 | qltur-g/- | - | note : Commit e5d2fb9 : maquette v2 (session factory-run) et passe Impeccable réunies, make check vert. Captures shots/ à jour (après la passe, non suivies par git). Reste à faire avant la validation : reporter Inviter, Quitter, réponse verrouillée, vue invité, touches 1–4 et pause avant le gagnant dans la spec, les tickets 01–03 et design.md. | -
- 2026-12-05 11:20 | claude-code/claude-opus-5-5 | -/- | - | note : Validation de l'utilisateur (spec, maquette e5d2fb9, tickets). Ajoutés à la spec (histoires 34-38, critères 22-26) et aux tickets 01-03 : Inviter, Quitter, réponse verrouillée, touches 1-4, pause avant le gagnant. Vue invité = vue non-hôte déjà couverte par les critères 5 et 14. Choix sans l'utilisateur : si l'hôte quitte, le joueur entré le plus tôt devient hôte ; un salon vide est supprimé. Polices @fontsource déjà embarquées par la passe de design. | -
- 2026-12-05 11:20 | claude-code/claude-opus-5-5 | qltur-g/mockup | ready | validation : spec, maquette et tickets | ouverts
- 2026-12-05 11:20 | claude-code/claude-opus-5-5 | qltur-g/01 | ready | next : lancer factory-developer | en cours
- 2026-12-05 11:23 | claude-code/claude-opus-5-5 | qltur-g/01 | ready | advance refusé (attempt-1, raisons dans le commit) | ready
- 2026-12-05 11:23 | claude-code/claude-opus-5-5 | qltur-g/01 | ready | next : lancer factory-developer | en cours
- 2026-12-05 11:23 | claude-code/claude-opus-5-5 | qltur-g/01 | ready | advance accepté (red) | code
- 2026-12-05 11:23 | claude-code/claude-opus-5-5 | qltur-g/01 | code | next : lancer factory-developer | en cours
- 2026-12-05 11:25 | claude-code/claude-opus-5-5 | qltur-g/01 | code | advance accepté (green) | review
- 2026-12-05 11:25 | claude-code/claude-opus-5-5 | qltur-g/01 | review | next : lancer factory-reviewer | en cours
- 2026-12-05 11:25 | claude-code/claude-opus-5-5 | -/- | - | note : Ticket 01 : app = create_app() au niveau module crée data.db (ignoré par git) à l'import ; laissé tel quel, à revoir si gênant (recommandation du développeur). | -
- 2026-12-05 11:27 | claude-code/claude-opus-5-5 | qltur-g/01 | review | revue docs/features/qltur-g/reviews/01-1.md lue | clean
- 2026-12-05 11:27 | claude-code/claude-opus-5-5 | qltur-g/01 | review | advance accepté (review-1) | security-review
- 2026-12-05 11:27 | claude-code/claude-opus-5-5 | qltur-g/01 | security-review | next : lancer factory-security-reviewer | en cours
- 2026-12-05 11:28 | claude-code/claude-opus-5-5 | qltur-g/01 | - | note : Revue 01-1 clean. Question 2 (architecture.md et modèle de menaces absents) : pas de factory-architect hors de factory next ; le chemin site v2 ne le demande pas, la spec porte les décisions d'implémentation. Leçon à écrire pour l'usine. Question 1 (module Salon pur, F-006) : à faire au ticket 02 avec le cœur Partie. | -
- 2026-12-05 11:29 | claude-code/claude-opus-5-5 | qltur-g/01 | security-review | revue docs/features/qltur-g/reviews/01-security-1.md lue | blocking
- 2026-12-05 11:29 | claude-code/claude-opus-5-5 | qltur-g/01 | security-review | advance accepté (security-1) | code
- 2026-12-05 11:29 | claude-code/claude-opus-5-5 | qltur-g/01 | code | next : lancer factory-developer | en cours
- 2026-12-05 11:29 | claude-code/claude-opus-5-5 | qltur-g/01 | - | note : Revue sécurité 01-1 : rapport sans ligne Status, écrit Status: blocking d'après le constat [blocking]. Questions : pas de factory-architect hors next (même décision qu'avant) ; flot de création de salons laissé en minor pour l'instant, à reprendre à la revue finale (plafond en code recommandé, limite Caddy = ticket tooling). | -
- 2026-12-05 11:30 | claude-code/claude-opus-5-5 | qltur-g/01 | code | advance accepté (green) | review
- 2026-12-05 11:30 | claude-code/claude-opus-5-5 | qltur-g/01 | review | next : lancer factory-reviewer | en cours
- 2026-12-05 11:30 | claude-code/claude-opus-5-5 | qltur-g/01 | - | note : Correctif 01 : BEGIN IMMEDIATE corrige la course sur la limite de 4, mais aucun test du dépôt ne la couvre (développeur sans droit sur les tests à l'étape code). Test de jointures simultanées à ajouter dans un ticket de correction ou à la revue finale, avec les mineurs restants (casse et Unicode du pseudo, encodeURIComponent, try/catch du polling, purge par requête). | -
- 2026-12-05 11:31 | claude-code/claude-opus-5-5 | qltur-g/01 | review | revue docs/features/qltur-g/reviews/01-2.md lue | blocking
- 2026-12-05 11:31 | claude-code/claude-opus-5-5 | qltur-g/01 | review | advance accepté (review-2) | tests-fix
- 2026-12-05 11:31 | claude-code/claude-opus-5-5 | qltur-g/01 | tests-fix | next : lancer factory-developer | en cours
- 2026-12-05 11:32 | claude-code/claude-opus-5-5 | qltur-g/01 | tests-fix | advance refusé (attempt-1, raisons dans le commit) | tests-fix
- 2026-12-05 11:32 | claude-code/claude-opus-5-5 | qltur-g/01 | tests-fix | next : lancer factory-developer | en cours
- 2026-12-05 11:32 | claude-code/claude-opus-5-5 | qltur-g/01 | - | note : tests-fix 01 refusé (aucun test nouveau rouge) : les tests de course sont des régressions d'un correctif déjà présent. Décision : garder ces tests et ajouter dans le même passage des tests rouges pour les mineurs de spec encore ouverts (pseudo unique sans tenir compte de la casse ni des caractères invisibles, story 7 ; message clair pour un pseudo vide). Leçon pour l'usine : tests-fix d'un correctif déjà en place. | -
- 2026-12-05 11:33 | claude-code/claude-opus-5-5 | qltur-g/01 | tests-fix | advance accepté (tests-fix-1) | code
