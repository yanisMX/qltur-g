# Spec: qltur-g, quiz de culture générale en multijoueur

Status: approved
Profile: full
Interface: web
Visibility: public

## Problem Statement

Un groupe d'amis veut s'affronter sur un quiz de culture générale, chacun sur son téléphone. Les jeux existants demandent un compte, une application ou une banque de questions figée. Le groupe veut entrer dans une partie en quelques secondes avec un code, choisir le sujet, même un sujet inattendu, et voir qui a gagné.

## Solution

Un site web mobile-first, sombre, sans compte. Un joueur crée un salon et reçoit un code. Il devient l'hôte. Les autres joueurs, 3 au plus, entrent le code et un pseudo. L'hôte choisit un thème (culture générale, géographie, histoire, drapeaux) ou écrit un thème libre. Il choisit aussi le nombre de questions (5, 10 ou 15). Haiku génère les questions au lancement. Un thème libre passe d'abord une vérification de conformité. Chaque question a 4 choix et un chrono de 15 s. Une bonne réponse rapporte de 500 à 1000 points selon la vitesse. À la fin, tous les joueurs voient le même classement. L'hôte relance une partie avec les mêmes joueurs. Un plafond par jour et par salon limite le coût des appels à Haiku.

## User Stories

1. En tant que joueur, je veux créer un salon sans compte, afin de lancer une partie tout de suite.
2. En tant qu'hôte, je veux un code de salon court et lisible, afin de le dicter ou de l'envoyer à mes amis.
3. En tant que joueur invité, je veux rejoindre un salon avec le code et un pseudo, afin de jouer sans compte.
4. En tant que joueur, je veux un message clair quand le code est inconnu, afin de corriger ma saisie.
5. En tant que joueur, je veux un message clair quand le salon est plein (4 joueurs), afin de savoir pourquoi je ne peux pas entrer.
6. En tant que joueur, je veux un message clair quand une partie est déjà en cours, afin d'attendre la suivante.
7. En tant que joueur, je veux un pseudo unique dans le salon, afin que le classement soit sans ambiguïté.
8. En tant que joueur dans le salon d'attente, je veux voir la liste des joueurs se mettre à jour, afin de savoir qui est là.
9. En tant qu'hôte, je veux choisir un des 4 thèmes proposés, afin de lancer vite une partie classique.
10. En tant qu'hôte, je veux écrire un thème libre, afin de jouer sur un sujet qui plaît au groupe.
11. En tant qu'hôte, je veux qu'un thème libre contraire à l'éthique soit refusé avec un message, afin que le site reste sain.
12. En tant qu'hôte, je veux choisir 5, 10 ou 15 questions, afin d'adapter la durée de la partie.
13. En tant qu'hôte, je veux être le seul à pouvoir lancer la partie, afin d'attendre que tout le monde soit là.
14. En tant que joueur, je veux des questions nouvelles en français à chaque partie, afin de ne pas rejouer les mêmes.
15. En tant que joueur, je veux voir un indicateur pendant la génération des questions, afin de savoir que la partie va commencer.
16. En tant que joueur, je veux un message clair si la génération échoue, afin que l'hôte puisse réessayer.
17. En tant que joueur, je veux voir une question et ses 4 choix en même temps que les autres joueurs, afin que la partie soit équitable.
18. En tant que joueur, je veux un chrono de 15 s bien visible, afin de savoir combien de temps il me reste.
19. En tant que joueur, je veux qu'une réponse soit définitive une fois choisie, afin que personne ne corrige après coup.
20. En tant que joueur, je veux gagner plus de points si je réponds juste et vite, afin que la rapidité compte.
21. En tant que joueur, je veux voir la bonne réponse après chaque question, afin d'apprendre quelque chose.
22. En tant que joueur, je veux que la question suivante arrive dès que tous ont répondu ou que le chrono est fini, afin que la partie garde son rythme.
23. En tant que joueur, je veux que les drapeaux s'affichent en emoji, afin que le thème drapeaux marche sans image externe.
24. En tant que joueur, je veux voir le classement final, identique sur tous les téléphones, afin de savoir qui a gagné.
25. En tant que joueur, je veux un classement qui se révèle avec un effet, afin que la fin soit un vrai moment.
26. En tant qu'hôte, je veux relancer une partie avec les mêmes joueurs, et changer le thème ou le nombre de questions si je veux, afin d'enchaîner.
27. En tant que joueur non hôte, je veux attendre sur le classement que l'hôte relance, afin de rester dans le salon.
28. En tant que joueur, je veux un message « revenez demain » quand le plafond de génération est atteint, afin de comprendre pourquoi la partie ne démarre pas.
29. En tant que propriétaire du site, je veux régler le modèle, `max_tokens` et les plafonds dans `.env`, afin de maîtriser le coût sans changer le code.
30. En tant que propriétaire du site, je veux que la clé Anthropic reste sur le serveur, afin qu'elle ne fuie jamais au navigateur.
31. En tant que propriétaire du site, je veux que les salons de plus de 24 h soient supprimés, afin de ne rien garder d'inutile.
32. En tant que joueur, je veux retrouver ma place dans le salon si je recharge la page, afin de ne pas perdre ma partie.
33. En tant que joueur sur téléphone, je veux une interface lisible au pouce et accessible (WCAG AA), afin de jouer confortablement.
34. En tant qu'hôte, je veux inviter mes amis depuis le salon (feuille de partage du téléphone ou copie du code), afin qu'ils entrent sans recopier le code à la main.
35. En tant que joueur, je veux quitter le salon ou la partie, afin de partir proprement sans bloquer les autres.
36. En tant que joueur, je veux voir que ma réponse est verrouillée et combien de joueurs ont répondu, afin de savoir où en est la question.
37. En tant que joueur sur ordinateur, je veux répondre avec les touches 1 à 4, afin de jouer au clavier.
38. En tant que joueur, je veux une courte pause avant l'affichage du gagnant, afin que la révélation crée du suspense.

## Acceptance Criteria

1. Depuis l'accueil, « Créer un salon » ouvre un salon d'attente qui affiche un code de 6 caractères (lettres majuscules et chiffres, sans 0/O ni 1/I). Le créateur y apparaît comme hôte. (1, 2)
2. Sur un second appareil, le code et un pseudo donnent accès au même salon. Les deux appareils voient les 2 joueurs en moins de 2 s. (3, 8)
3. Un code inconnu affiche « Salon introuvable ». Un 5e joueur voit « Salon complet ». Un pseudo déjà pris est refusé. Pendant une partie, l'entrée affiche « Partie en cours ». (4, 5, 6, 7)
4. Quatre joueurs peuvent être dans le même salon moins d'1 min après la création du code, sans créer de compte. (3, critère de réussite 2)
5. Seul l'hôte voit les réglages : 4 thèmes proposés, un champ de thème libre et un choix 5, 10 ou 15 questions. Un joueur non hôte ne peut pas lancer la partie, ni par l'interface ni par l'API. (9, 10, 12, 13)
6. Un thème libre que la vérification de conformité refuse affiche un message de refus. Aucune partie ne démarre et aucune question n'est générée. (11)
7. Au lancement, tous les appareils affichent un état « Génération des questions… ». La partie démarre avec le nombre de questions choisi. Chaque question est en français et a 4 choix, dont une seule bonne réponse. (14, 15, 17)
8. Si la génération échoue (erreur, refus du modèle ou JSON invalide), le salon revient à l'attente avec un message. L'hôte peut relancer. (16)
9. Chaque question affiche un chrono de 15 s, calculé par le serveur. Une réponse envoyée après l'échéance vaut 0 point. Une seconde réponse à la même question est refusée. (18, 19)
10. Une bonne réponse vaut 1000 points au début et 500 points à la fin du chrono, en décroissance linéaire. Une mauvaise réponse ou une absence de réponse vaut 0. (20)
11. Après chaque question, la bonne réponse s'affiche. La question suivante arrive quand tous les joueurs ont répondu ou quand le chrono est fini. (21, 22)
12. Une question du thème drapeaux affiche un drapeau en emoji. Aucune image n'est chargée d'un domaine externe. (23)
13. En fin de partie, tous les appareils affichent le même classement (pseudos, scores, rangs), avec une animation de révélation. L'animation respecte `prefers-reduced-motion`. (24, 25)
14. Depuis le classement, l'hôte relance une partie avec les mêmes joueurs, avec le même thème ou un autre. Les non-hôtes voient « En attente de l'hôte ». (26, 27)
15. Deux téléphones jouent une partie complète dans un salon, voient le même classement, puis l'hôte relance une nouvelle partie. (critère de réussite 1)
16. Quand le plafond de parties générées est atteint, pour le jour ou pour le salon, le lancement affiche « Limite atteinte, revenez demain ». Haiku n'est pas appelé. (28)
17. Le modèle, `max_tokens`, le plafond par jour et le plafond par salon se règlent dans `.env`. `.env.example` les documente. (29)
18. Aucune réponse de l'API ni aucun fichier servi au navigateur ne contient la clé Anthropic. Avant la fin de la question, l'API ne donne pas la bonne réponse. (30)
19. Les salons créés il y a plus de 24 h ne sont plus accessibles et sont supprimés de la base. (31)
20. Recharger la page pendant une partie remet le joueur à sa place, avec son pseudo et son score. (32)
21. Sur un écran de 360 px de large, tout est utilisable sans défilement horizontal. Les cibles tactiles mesurent au moins 44 px. Les contrastes respectent WCAG AA. (33)
22. Dans le salon, « Inviter » ouvre la feuille de partage avec un lien `/?code=XXXXXX`, ou copie le code si le partage n'existe pas. Le bouton de copie copie le code. Ouvrir le lien préremplit le code à l'accueil. (34)
23. « Quitter » demande une confirmation pendant une partie, retire le joueur du salon et le ramène à l'accueil. Si l'hôte quitte, le joueur entré le plus tôt devient l'hôte. Un salon vide est supprimé. (35)
24. Après un choix, l'écran affiche « Réponse verrouillée » et le nombre de joueurs qui ont répondu. Les autres choix sont désactivés jusqu'à la révélation. (19, 36)
25. Pendant une question, les touches 1 à 4 choisissent les réponses A à D. Chaque choix porte sa lettre. (37)
26. Le classement se révèle du dernier au 2e, puis marque une pause d'environ 1 s avant le gagnant. Avec `prefers-reduced-motion`, tout s'affiche sans animation ni pause. (25, 38)

## Implementation Decisions

- **Socle** : API FastAPI et front React (Vite, shadcn/ui) sur la même origine. Base SQLite via `DATABASE_PATH`.
- **Modules prévus** (deep modules, interfaces étroites) :
  - *Salon* : créer, rejoindre, lister les joueurs, rôle d'hôte, limite de 4, pseudo unique, purge après 24 h.
  - *Partie* : machine à états `attente → génération → question → révélation → … → classement → attente`. Échéances calculées par une horloge injectable. Calcul du score. Une réponse par joueur et par question.
  - *Générateur de questions* : interface `générer(thème, nombre) → liste de questions` et `vérifier_thème(texte) → accepté | refusé(motif)`. L'implémentation réelle utilise le SDK `anthropic` Python avec `claude-haiku-5-5` et une sortie structurée JSON (`output_config.format`). Elle vérifie `stop_reason` (refus, `max_tokens`) avant de lire le contenu. Une implémentation factice sert aux tests et au développement sans clé.
  - *Quota* : compteur de parties générées par jour (UTC) et par salon, lu avant tout appel au générateur.
- **Identité d'un joueur** : un jeton opaque aléatoire, remis à l'entrée dans le salon et gardé dans `localStorage`. Il authentifie les actions du joueur (répondre ; lancer et relancer pour l'hôte). Il sert aussi au retour après rechargement.
- **Synchro** : le client interroge un point d'état du salon environ chaque seconde (polling). Le serveur renvoie l'état courant et l'échéance de la question. Pas de WebSocket.
- **Validation** : chaque question générée est validée avant usage (4 choix distincts, un index de bonne réponse valide, du texte non vide). Une partie dont la génération est invalide ne démarre pas.
- **Thème libre** : longueur bornée. Il est envoyé au modèle comme une donnée délimitée, jamais comme une instruction. La vérification de conformité précède la génération.
- **Configuration `.env`** : `ANTHROPIC_API_KEY`, `QUIZ_MODEL` (défaut `claude-haiku-5-5`), `QUIZ_MAX_TOKENS`, `QUIZ_DAILY_CAP`, `QUIZ_ROOM_CAP`.
- **Données (SQLite)** : salons (code, hôte, état, réglages, date de création), joueurs (pseudo, jeton haché, score), questions de la partie courante, réponses (joueur, question, choix, instant), compteur quotidien.
- **Pages** (`web/pages.txt`) : accueil (créer ou rejoindre), salon (attente et réglages de l'hôte), partie (question, chrono, révélation), classement.
- **Référence visuelle** : la maquette du commit `e5d2fb9` et ses captures `shots/`. Polices Bricolage Grotesque et Inter embarquées via `@fontsource`.

## Direction visuelle

- Produit : un quiz entre amis sur téléphone, qu'on lance en quelques secondes avec un code.
- Caractère : épuré, vif, joueur, jamais criard. Mobile first : une seule colonne, peu de cadres et de bordures, beaucoup d'air, une action principale par écran. Le chrono met de la tension, le classement donne la récompense.
- Univers : un plateau de jeu télévisé la nuit. Fond nuit #0E1020, accent ambre #FFB020, corail #FF5A5F pour l'erreur et l'urgence, menthe #3DDC97 pour la bonne réponse. Titres en Bricolage Grotesque, texte en Inter.
- Moment fort : la révélation du classement final. Les rangs montent un à un, le gagnant en dernier, dans un halo ambre.
- Signature : la barre de chrono ambre qui se vide sur toute la largeur, puis vire au corail dans les 5 dernières secondes. Les 4 choix sont de gros blocs faits pour le pouce, qui s'adaptent à la taille de l'écran : ils remplissent la hauteur libre sous la question (grille 2×2, ou 4 lignes si l'écran est étroit ou le texte long), sans défilement sur un téléphone.

## Testing Decisions

- Un bon test vérifie un comportement observable de l'extérieur : une requête HTTP et sa réponse, ou un écran et ses textes. Il ne vérifie jamais un détail interne.
- **Seam principal : l'API HTTP** (TestClient FastAPI). Les tests des salons, des parties, du score, des quotas et des refus passent par elle. Ils utilisent le générateur factice et une horloge injectée.
- **Seam du générateur** : l'interface du générateur de questions. Les tests de l'implémentation Haiku remplacent le client `anthropic` par un double. Ils vérifient la validation du JSON, le traitement d'un refus et de `max_tokens`, et la délimitation du thème libre. Aucun appel réel au réseau dans `make check`.
- **Front** : Vitest et Testing Library sur les pages, avec l'API simulée. Ils couvrent les états d'attente, de question, de révélation et de classement, ainsi que les messages d'erreur.
- **Prior art** : `tests/test_health.py` (TestClient) et `web/src/App.test.tsx` (Testing Library).

## Out of Scope

- Comptes, connexion, profils persistants.
- Chat entre joueurs.
- Historique des parties et statistiques.
- Questions écrites à la main par les joueurs.
- Partage sur les réseaux sociaux.
- Plus de 4 joueurs par salon.
- Cache ou réutilisation des questions générées.
- WebSocket ou temps réel poussé.

## Further Notes

- Langue : français. Accessibilité : WCAG AA.
- Profil complet choisi par l'utilisateur : la clé Anthropic vit sur le serveur, et le thème libre est une entrée utilisateur envoyée au modèle (risque d'injection de prompt). Le modèle de menaces de `architecture.md` couvre la clé, l'injection par le thème libre, l'abus du quota et la triche (bonne réponse exposée trop tôt, réponse hors délai).
- Coût indicatif : Haiku 5.5 coûte 0,10 $ par million de tokens en entrée et 0,50 $ en sortie. Une partie de 15 questions reste bien en dessous d'un centime. Le plafond quotidien borne le pire cas.
- Une clé locale pour les essais : `ant auth login`, ou `ANTHROPIC_API_KEY` dans `.env`. Sans clé, le générateur factice suffit pour développer et tester.
