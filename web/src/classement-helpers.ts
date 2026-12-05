// Aides communes aux tests du classement (ticket 03). Pas de test ici.
import { vi } from "vitest";

export type Joueur = { pseudo: string; host: boolean; score: number; answered: boolean };

export const camille: Joueur = { pseudo: "Camille", host: true, score: 900, answered: true };
export const nora: Joueur = { pseudo: "Nora", host: false, score: 700, answered: true };
export const yanis: Joueur = { pseudo: "Yanis", host: false, score: 450, answered: true };
export const leo: Joueur = { pseudo: "Léo", host: false, score: 200, answered: true };

export const ranking = [
  { rank: 1, pseudo: "Camille", score: 900 },
  { rank: 2, pseudo: "Nora", score: 700 },
  { rank: 3, pseudo: "Yanis", score: 450 },
  { rank: 4, pseudo: "Léo", score: 200 },
];

export function classement(moi: Joueur, over: Record<string, unknown> = {}) {
  return {
    code: "K7M2QX",
    state: "classement",
    me: { pseudo: moi.pseudo, host: moi.host },
    players: [camille, nora, yanis, leo],
    settings: { theme: "drapeaux", count: 10, custom_theme: null },
    message: null,
    question: null,
    ranking,
    ...over,
  };
}

export const relance = {
  code: "K7M2QX",
  state: "question",
  me: { pseudo: "Camille", host: true },
  players: [camille, nora, yanis, leo].map((p) => ({ ...p, score: 0, answered: false })),
  settings: { theme: "histoire", count: 5, custom_theme: null },
  message: null,
  question: {
    index: 0,
    total: 5,
    text: "Qui a bâti cette pyramide ?",
    choices: ["Khéops", "Ramsès", "Toutânkhamon", "Néfertiti"],
    flag: null,
    remaining_ms: 15000,
    answered_count: 0,
    my_choice: null,
    correct: null,
  },
  ranking: null,
};

export const reply = (status: number, body: unknown) =>
  Promise.resolve(new Response(JSON.stringify(body), { status }));

/** API simulée : `courant()` donne l'état du GET ; `onStart` répond au POST /start. */
export function stubApi(
  courant: () => unknown,
  onStart: (corps: unknown) => Promise<Response> = (c) => reply(200, c),
) {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (init?.method === "POST") {
      if (url.endsWith("/start")) return onStart(JSON.parse(String(init.body)));
      return Promise.resolve(new Response(null, { status: 204 }));
    }
    return reply(200, courant());
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

export const startPosts = (api: ReturnType<typeof stubApi>) =>
  api.mock.calls.filter(([u, i]) => String(u).endsWith("/start") && i?.method === "POST");

export function session() {
  localStorage.setItem("qltur-g:session", JSON.stringify({ code: "K7M2QX", token: "tok-1" }));
}

/** `prefers-reduced-motion` simulé par matchMedia. */
export function stubMotion(reduit: boolean) {
  vi.stubGlobal(
    "matchMedia",
    (query: string) => ({
      matches: query.includes("prefers-reduced-motion") ? reduit : false,
      media: query,
      addEventListener: () => {},
      removeEventListener: () => {},
      addListener: () => {},
      removeListener: () => {},
      onchange: null,
      dispatchEvent: () => false,
    }),
  );
}
