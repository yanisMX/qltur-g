# 02: Partie — réglages de l'hôte, questions, chrono et score

Status: in-progress
Blocked by: 01
Spec stories: 9, 12, 13, 15, 17, 18, 19, 20, 21, 22, 23, 36, 37
Security boundary: yes

## What to build
L'hôte choisit un des 4 thèmes proposés et 5, 10 ou 15 questions, puis lance. La partie suit la machine à états `attente → génération → question → révélation → … → classement`, avec des échéances calculées par le serveur. Les questions viennent du générateur, derrière son interface ; ce ticket livre le générateur factice (questions en français, 4 choix, drapeaux en emoji). Chaque joueur répond une seule fois par question. Le score suit le bonus de rapidité. L'écran de partie affiche la barre de chrono signature et la grille de choix 2×2.

## Acceptance criteria
- [ ] Critère spec 5 : seul l'hôte voit les réglages (4 thèmes, 5/10/15 questions) ; un non-hôte ne peut pas lancer, ni par l'interface ni par l'API.
- [ ] Critère spec 7 (générateur factice) : au lancement, tous les appareils affichent « Génération des questions… », puis la partie démarre avec le nombre choisi ; chaque question a 4 choix, dont une seule bonne réponse.
- [ ] Critère spec 9 : chrono de 15 s calculé par le serveur ; une réponse hors délai vaut 0 ; une seconde réponse à la même question est refusée.
- [ ] Critère spec 10 : bonne réponse = 1000 points au début, 500 à la fin, en décroissance linéaire ; mauvaise ou absente = 0.
- [ ] Critère spec 11 : la bonne réponse s'affiche après chaque question ; la suivante arrive quand tous ont répondu ou à la fin du chrono.
- [ ] Critère spec 12 : une question drapeaux affiche un emoji ; aucune image externe n'est chargée.
- [ ] Critère spec 18 (triche) : avant la fin d'une question, l'API ne donne pas la bonne réponse.
- [ ] Critère spec 20 (partie partie) : recharger pendant une partie remet le joueur à sa place avec son score.
- [ ] Critère spec 23 (partie partie) : « Quitter » pendant une partie demande une confirmation ; le joueur sort, la partie continue pour les autres.
- [ ] Critère spec 24 : après un choix, « Réponse verrouillée » et le nombre de joueurs qui ont répondu ; les autres choix sont désactivés jusqu'à la révélation.
- [ ] Critère spec 25 : les touches 1 à 4 choisissent A à D ; chaque choix porte sa lettre.

## Seams under test
- API HTTP, avec générateur factice et horloge injectés.
- Page partie (Vitest + Testing Library).

## Notes
L'interface du générateur (`générer(thème, nombre)`) est posée ici ; le ticket 04 en livre l'implémentation Haiku.

Suit `docs/features/qltur-g/architecture.md` (section du ticket 02 et protections C10, C11, C19 à C23). En plus :
- Extraire `salon.py` de `api.py` sans changer le comportement (les tests de 01 servent de filet).
- Serveur de la relance : `/start` accepté depuis `classement`, scores remis à 0, `ranking` dans la vue. Le ticket 03 reste un ticket front.
- Entrée d'un joueur permise en `attente` et en `classement` ; refusée (« Partie en cours ») pendant `generation`, `question` et `revelation`.
- Mineurs repris de 01 : pseudo avec un caractère Cc ou Cf, ou de clé vide, refusé par un 422 lisible ; `IntegrityError` traduit en 409 ; purge au plus une fois par minute ; plafond de 500 salons vivants (503) ; `try/catch` autour du polling.
