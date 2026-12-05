# Brief : qltur-g

Contrat rempli par le skill brief le 2026-12-05 et validé par l'utilisateur.

| Champ | Valeur | Source |
|---|---|---|
| Site | `qltur-g` | QCM |
| Objectif | QCM de culture générale multijoueur : on crée un salon, on partage un code, on joue en invité, puis classement et relance | Contrat |
| Public | Amis qui jouent ensemble, sur téléphone (mobile-first) | Contrat |
| Format | Nombre de questions choisi par l'hôte (5, 10 ou 15), 4 choix par question | QCM |
| Chrono | 15 s par question, horloge serveur | QCM |
| Score | Bonus de rapidité : 500 à 1000 points par bonne réponse selon le temps restant ; 0 si faux ou hors délai | QCM |
| Salon | 4 joueurs au plus, en invités (pseudo), rejoints par un code ; le créateur est l'hôte | Contrat + QCM |
| Thèmes | 4 proposés (culture générale, géographie, histoire, drapeaux) ou un thème libre saisi par l'hôte | Contrat + QCM |
| Questions | Générées en direct par Haiku (`claude-haiku-5-5`, SDK `anthropic` Python) à chaque partie, sortie JSON structurée ; `max_tokens` et réglages dans `.env` | QCM |
| Conformité | Un thème libre passe d'abord une vérification par Haiku ; un thème non éthique est refusé avec un message | QCM |
| Coût | Plafond de parties générées par jour et par salon (`.env`) ; au-delà, « revenez demain » | QCM |
| Fin de partie | Classement commun ; l'hôte seul relance une partie avec les mêmes joueurs | Contrat + QCM |
| Critère de réussite | 1) Deux téléphones rejoignent un salon par code, jouent une partie, voient le même classement, puis l'hôte relance. 2) Quatre joueurs sont dans un salon moins d'1 min après la création du code, sans compte | QCM |
| Thème visuel | « Plateau TV de nuit » : nuit #0E1020, ambre #FFB020, corail #FF5A5F, menthe #3DDC97 ; Bricolage Grotesque (titres) + Inter (texte) ; moment fort : la révélation du classement | QCM |
| Données | Salons, joueurs, questions et scores éphémères en SQLite, purgés après 24 h ; aucun compte | Défaut |
| Synchro | Polling environ 1 s du client vers l'API ; échéances du chrono calculées par le serveur | Défaut |
| Visibilité | public, après scan gitleaks | QCM |
| Profil | complet (clé Anthropic sur le serveur, environ 5 tickets, revue de sécurité) | QCM |
| Dossier | `~/dev/qltur-g` | Défaut |
| Contraintes | Français, WCAG AA | Défaut |
| Hors périmètre | Comptes, chat, historique des parties, questions écrites par les joueurs, partage social, plus de 4 joueurs | Défaut |
