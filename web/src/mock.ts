// Données factices de la maquette : aucun appel à l'API.
export const players = [
  { pseudo: "Camille", host: true, score: 7450 },
  { pseudo: "Yanis", host: false, score: 6120 },
  { pseudo: "Nora", host: false, score: 4800 },
  { pseudo: "Léo", host: false, score: 2300 },
];

// Le joueur de cet appareil (maquette).
export const me = "Yanis";

export const themes = ["Culture générale", "Géographie", "Histoire", "Drapeaux"];

export const question = {
  theme: "Drapeaux",
  index: 4,
  total: 10,
  text: "Quel pays porte ce drapeau ?",
  // Le sujet d'une question drapeaux : affiché en grand, au-dessus de la question.
  flag: "🇧🇷",
  // Réponses déjà verrouillées par les autres joueurs (maquette).
  locked: 2,
  seats: 4,
  choices: ["Portugal", "Brésil", "Colombie", "Argentine"],
  answer: 1,
  secondsLeft: 8,
  duration: 15,
};

export const roomCode = "K7M2QX";
