# 01: Salon — créer, rejoindre et attendre

Status: in-progress
Blocked by: None
Spec stories: 1, 2, 3, 4, 5, 6, 7, 8, 31, 32, 33, 34, 35
Security boundary: yes

## What to build
La tranche verticale du salon. L'accueil propose « Créer un salon » et « Rejoindre » (code + pseudo). Le créateur devient l'hôte. Chaque joueur reçoit un jeton opaque, gardé dans `localStorage`, qui l'identifie et lui rend sa place après un rechargement. Le salon d'attente affiche le code et la liste des joueurs, mise à jour par polling environ chaque seconde. Les salons de plus de 24 h sont purgés. Le style suit la Direction visuelle (fond nuit, Bricolage Grotesque et Inter, mobile-first).

## Acceptance criteria
- [ ] Critère spec 1 : « Créer un salon » ouvre un salon d'attente avec un code de 6 caractères (majuscules et chiffres, sans 0/O ni 1/I) ; le créateur apparaît comme hôte.
- [ ] Critère spec 2 : sur un second appareil, le code et un pseudo donnent accès au même salon ; les deux voient les 2 joueurs en moins de 2 s.
- [ ] Critère spec 3 : code inconnu → « Salon introuvable » ; 5e joueur → « Salon complet » ; pseudo déjà pris → refusé ; salon en partie → « Partie en cours ».
- [ ] Critère spec 4 : quatre joueurs peuvent être dans le salon sans compte.
- [ ] Critère spec 19 : un salon créé il y a plus de 24 h n'est plus accessible et est supprimé de la base.
- [ ] Critère spec 20 (partie salon) : recharger la page remet le joueur dans le salon avec son pseudo.
- [ ] Critère spec 21 : sur 360 px de large, pas de défilement horizontal ; cibles tactiles d'au moins 44 px ; contrastes WCAG AA.
- [ ] Critère spec 22 : « Inviter » partage le lien `/?code=XXXXXX` ou copie le code ; le bouton de copie copie le code ; le lien préremplit le code à l'accueil.
- [ ] Critère spec 23 : « Quitter » retire le joueur et le ramène à l'accueil ; si l'hôte quitte, le joueur entré le plus tôt devient hôte ; un salon vide est supprimé.

## Seams under test
- API HTTP (TestClient FastAPI), avec une horloge injectée pour la purge.
- Pages accueil et salon (Vitest + Testing Library, API simulée).

## Notes
Jeton stocké haché en base. Les refus (code, salon plein, pseudo) passent par l'API, pas seulement par le module Salon.
