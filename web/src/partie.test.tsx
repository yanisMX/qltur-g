/**
 * Ticket 02 : réglages de l'hôte et page partie, API simulée (fetch).
 * Contrat : GET /api/rooms/{code} rend un RoomState (state, me, players[{pseudo, host, score,
 * answered}], settings, message, question{index, total, text, choices, flag, remaining_ms,
 * answered_count, my_choice, correct}, ranking). POST /api/rooms/{code}/start {theme, count},
 * POST /api/rooms/{code}/answer {question, choice}, POST /api/rooms/{code}/leave.
 * L'App choisit la page selon `state` : attente et generation -> Room, question et revelation
 * -> Game.
 */
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "@/App";

type Joueur = { pseudo: string; host: boolean; score: number; answered: boolean };
const camille: Joueur = { pseudo: "Camille", host: true, score: 0, answered: false };
const yanis: Joueur = { pseudo: "Yanis", host: false, score: 1450, answered: false };

type Question = {
  index: number;
  total: number;
  text: string;
  choices: string[];
  flag: string | null;
  remaining_ms: number;
  answered_count: number;
  my_choice: number | null;
  correct: number | null;
};

const question: Question = {
  index: 3,
  total: 10,
  text: "Quel pays porte ce drapeau ?",
  choices: ["Portugal", "Japon", "Kenya", "Pérou"],
  flag: "🇯🇵",
  remaining_ms: 11400,
  answered_count: 2,
  my_choice: null,
  correct: null,
};

function etat(state: string, over: Record<string, unknown> = {}) {
  const moi = (over.me as Joueur | undefined) ?? yanis;
  return {
    code: "K7M2QX",
    state,
    me: { pseudo: moi.pseudo, host: moi.host },
    players: [camille, yanis, { ...camille, pseudo: "Nora", host: false }, { ...yanis, pseudo: "Léo" }],
    settings: { theme: "drapeaux", count: 10, custom_theme: null },
    message: null,
    question: null,
    ranking: null,
    ...over,
  };
}

const jeu = (q: Partial<Question> = {}, over: Record<string, unknown> = {}) =>
  etat("question", { question: { ...question, ...q }, ...over });

function reply(status: number, body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

type Handler = (url: string, init?: RequestInit) => Promise<Response>;
function stubApi(handler: Handler) {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) =>
    handler(String(input), init),
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

/** Une API qui rend `salon` pour GET et `{locked: true}` ou 204 pour les POST. */
function stubSalon(salon: unknown) {
  return stubApi(async (url, init) => {
    if (init?.method === "POST") {
      return url.endsWith("/leave")
        ? Promise.resolve(new Response(null, { status: 204 }))
        : reply(200, url.endsWith("/answer") ? { locked: true } : salon);
    }
    return reply(200, salon);
  });
}

const posts = (api: ReturnType<typeof stubApi>, fin: string) =>
  api.mock.calls.filter(([url, init]) => String(url).endsWith(fin) && init?.method === "POST");

const corps = (appel: unknown[]) => JSON.parse(String((appel[1] as RequestInit).body));

function session() {
  localStorage.setItem("qltur-g:session", JSON.stringify({ code: "K7M2QX", token: "tok-1" }));
}

beforeEach(() => {
  localStorage.clear();
  window.history.pushState({}, "", "/");
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("réglages de l'hôte", () => {
  it("critère 5 : l'hôte voit les 4 thèmes, 5/10/15 questions et le bouton de lancement", async () => {
    session();
    stubSalon(etat("attente", { me: camille }));
    render(<App />);
    await screen.findByRole("heading", { name: "Salon d'attente" });
    for (const theme of ["Culture générale", "Géographie", "Histoire", "Drapeaux"]) {
      expect(screen.getByRole("radio", { name: theme })).toBeInTheDocument();
    }
    for (const n of ["5", "10", "15"]) {
      expect(screen.getByRole("radio", { name: n })).toBeInTheDocument();
    }
    expect(screen.getByRole("button", { name: "Lancer la partie" })).toBeInTheDocument();
  });

  it("critère 5 : un non-hôte ne voit ni réglages ni bouton de lancement", async () => {
    session();
    stubSalon(etat("attente", { me: yanis }));
    render(<App />);
    await screen.findByRole("heading", { name: "Salon d'attente" });
    expect(screen.queryByRole("button", { name: "Lancer la partie" })).not.toBeInTheDocument();
    expect(screen.queryByRole("radio")).not.toBeInTheDocument();
  });

  it("critère 5 : Lancer envoie le thème et le nombre choisis, avec le jeton", async () => {
    session();
    const api = stubSalon(etat("attente", { me: camille }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("radio", { name: "Drapeaux" }));
    await user.click(screen.getByRole("radio", { name: "5" }));
    await user.click(screen.getByRole("button", { name: "Lancer la partie" }));
    const [appel] = posts(api, "/api/rooms/K7M2QX/start");
    expect(corps(appel)).toMatchObject({ theme: "drapeaux", count: 5 });
    expect(new Headers((appel[1] as RequestInit).headers).get("Authorization")).toBe(
      "Bearer tok-1",
    );
  });

  it.each([
    ["Culture générale", "culture"],
    ["Géographie", "geographie"],
    ["Histoire", "histoire"],
  ])("critère 5 : le thème %s part sous la clé %s", async (libelle, cle) => {
    session();
    const api = stubSalon(etat("attente", { me: camille }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("radio", { name: libelle }));
    await user.click(screen.getByRole("radio", { name: "15" }));
    await user.click(screen.getByRole("button", { name: "Lancer la partie" }));
    expect(corps(posts(api, "/start")[0])).toMatchObject({ theme: cle, count: 15 });
  });

  it("critère 7 : en génération, tous les appareils affichent « Génération des questions… »", async () => {
    session();
    stubSalon(etat("generation", { me: yanis }));
    render(<App />);
    expect(await screen.findByText("Génération des questions…")).toBeInTheDocument();
  });

  it("critère 7 : le message d'échec de la génération s'affiche dans le salon", async () => {
    session();
    stubSalon(etat("attente", { me: yanis, message: "La génération a échoué, réessayez." }));
    render(<App />);
    expect(await screen.findByText("La génération a échoué, réessayez.")).toBeInTheDocument();
  });

  it("critère 7 : un refus du lancement s'affiche à l'hôte", async () => {
    session();
    stubApi(async (_url, init) =>
      init?.method === "POST"
        ? reply(502, { detail: "La génération a échoué, réessayez." })
        : reply(200, etat("attente", { me: camille })),
    );
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: "Lancer la partie" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("La génération a échoué");
  });
});

describe("page partie", () => {
  it("critère 7 : la question et ses 4 choix s'affichent", async () => {
    session();
    stubSalon(jeu());
    render(<App />);
    expect(
      await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" }),
    ).toBeInTheDocument();
    for (const choix of question.choices) {
      expect(screen.getByRole("button", { name: new RegExp(choix) })).toBeInTheDocument();
    }
  });

  it("critère 9 : la barre de chrono suit remaining_ms du serveur", async () => {
    session();
    stubSalon(jeu({ remaining_ms: 11400 }));
    render(<App />);
    const barre = await screen.findByRole("progressbar", { name: "Temps restant" });
    expect(barre).toHaveAttribute("aria-valuenow", "12");
  });

  it("critère 12 : une question drapeaux affiche l'emoji et aucune image", async () => {
    session();
    stubSalon(jeu());
    const { container } = render(<App />);
    await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" });
    expect(screen.getByText("🇯🇵")).toBeInTheDocument();
    expect(container.querySelectorAll("img")).toHaveLength(0);
  });

  it("critère 25 : chaque choix porte sa lettre A à D", async () => {
    session();
    stubSalon(jeu());
    render(<App />);
    await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" });
    const boutons = question.choices.map((c) => screen.getByRole("button", { name: new RegExp(c) }));
    boutons.forEach((bouton, i) => {
      expect(bouton.textContent).toMatch(new RegExp(`^${"ABCD"[i]}`));
    });
  });

  it.each([
    ["1", 0],
    ["2", 1],
    ["3", 2],
    ["4", 3],
  ])("critère 25 : la touche %s choisit le choix d'index %i", async (touche, choix) => {
    session();
    const api = stubSalon(jeu());
    render(<App />);
    await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" });
    fireEvent.keyDown(window, { key: touche });
    await waitFor(() => expect(posts(api, "/api/rooms/K7M2QX/answer")).toHaveLength(1));
    expect(corps(posts(api, "/answer")[0])).toEqual({ question: 3, choice: choix });
  });

  it("critère 25 : une autre touche n'envoie rien", async () => {
    session();
    const api = stubSalon(jeu());
    render(<App />);
    await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" });
    fireEvent.keyDown(window, { key: "5" });
    fireEvent.keyDown(window, { key: "0" });
    expect(posts(api, "/answer")).toHaveLength(0);
  });

  it("critère 9 : cliquer sur un choix envoie la réponse avec le jeton", async () => {
    session();
    const api = stubSalon(jeu());
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: /Kenya/ }));
    const [appel] = posts(api, "/answer");
    expect(corps(appel)).toEqual({ question: 3, choice: 2 });
    expect(new Headers((appel[1] as RequestInit).headers).get("Authorization")).toBe(
      "Bearer tok-1",
    );
  });

  it("critère 24 : après un choix, « Réponse verrouillée », le compteur et les autres choix désactivés", async () => {
    session();
    stubSalon(jeu({ my_choice: 1, answered_count: 2 }));
    render(<App />);
    expect(await screen.findByText(/Réponse verrouillée/)).toBeInTheDocument();
    expect(screen.getByText(/2\s*\/\s*4/)).toBeInTheDocument();
    for (const choix of ["Portugal", "Kenya", "Pérou"]) {
      expect(screen.getByRole("button", { name: new RegExp(choix) })).toBeDisabled();
    }
  });

  it.each([["metaKey"], ["ctrlKey"], ["altKey"]])(
    "critère 25 : la touche 1 avec %s n'envoie rien",
    async (modif) => {
      session();
      const api = stubSalon(jeu());
      render(<App />);
      await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" });
      fireEvent.keyDown(window, { key: "1", [modif]: true });
      expect(posts(api, "/answer")).toHaveLength(0);
    },
  );

  it("critère 24 et 9 : une réponse refusée (409) n'est ni verrouillée ni juste à la révélation", async () => {
    session();
    let refusee = false;
    stubApi(async (url, init) => {
      if (init?.method === "POST") {
        if (url.endsWith("/answer")) {
          refusee = true;
          return reply(409, { detail: "Aucune question ouverte" });
        }
        return Promise.resolve(new Response(null, { status: 204 }));
      }
      return reply(
        200,
        refusee
          ? etat("revelation", { question: { ...question, my_choice: null, correct: 1, remaining_ms: 0 } })
          : jeu(),
      );
    });
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: /Japon/ }));
    await screen.findByText(/Temps écoulé/, undefined, { timeout: 4000 });
    expect(screen.queryByText("C'est juste !")).not.toBeInTheDocument();
    expect(screen.queryByText(/Votre choix/)).not.toBeInTheDocument();
  });

  it("critère 24 : un choix verrouillé ne repart pas avec une touche", async () => {
    session();
    const api = stubSalon(jeu({ my_choice: 1 }));
    render(<App />);
    await screen.findByText(/Réponse verrouillée/);
    fireEvent.keyDown(window, { key: "3" });
    expect(posts(api, "/answer")).toHaveLength(0);
  });

  it("critère 24 : sans choix, rien n'est verrouillé", async () => {
    session();
    stubSalon(jeu({ my_choice: null }));
    render(<App />);
    await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" });
    expect(screen.queryByText(/Réponse verrouillée/)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Kenya/ })).toBeEnabled();
  });

  it("critère 11 : à la révélation, la bonne réponse est marquée et les choix sont fermés", async () => {
    session();
    stubSalon(
      etat("revelation", { question: { ...question, my_choice: 2, correct: 1, remaining_ms: 0 } }),
    );
    render(<App />);
    const bonne = await screen.findByRole("button", { name: /Japon/ });
    expect(within(bonne).getByText("Bonne réponse")).toBeInTheDocument();
    for (const choix of ["Portugal", "Kenya", "Pérou"]) {
      const bouton = screen.getByRole("button", { name: new RegExp(choix) });
      expect(within(bouton).queryByText("Bonne réponse")).not.toBeInTheDocument();
      expect(bouton).toBeDisabled();
    }
  });

  it("critère 20 : après un rechargement, la partie en cours revient avec le score du joueur", async () => {
    session();
    stubSalon(jeu());
    render(<App />);
    expect(
      await screen.findByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Yanis")).toBeInTheDocument();
    expect(screen.getByText(/1\D?450/)).toBeInTheDocument();
  });
});

describe("quitter pendant la partie", () => {
  it("critère 23 : Quitter demande une confirmation ; refusée, le joueur reste", async () => {
    session();
    const api = stubSalon(jeu());
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByText("Quitter"));
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(posts(api, "/leave")).toHaveLength(0);
    expect(localStorage.getItem("qltur-g:session")).not.toBeNull();
    expect(screen.getByRole("heading", { level: 1, name: "Quel pays porte ce drapeau ?" })).toBeInTheDocument();
  });

  it("critère 23 : confirmée, Quitter prévient l'API, efface la session et ramène à l'accueil", async () => {
    session();
    const api = stubSalon(jeu());
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByText("Quitter"));
    expect(await screen.findByRole("heading", { level: 1, name: "qltur-g" })).toBeInTheDocument();
    const [appel] = posts(api, "/api/rooms/K7M2QX/leave");
    expect(new Headers((appel[1] as RequestInit).headers).get("Authorization")).toBe(
      "Bearer tok-1",
    );
    expect(localStorage.getItem("qltur-g:session")).toBeNull();
  });
});

describe("texte du serveur et réseau", () => {
  const html = "<img src=x onerror=alert(1)>";

  it("C22 : une question piégée s'affiche comme texte, sans image", async () => {
    session();
    stubSalon(jeu({ text: html, flag: null }));
    const { container } = render(<App />);
    expect(await screen.findByText(html)).toBeInTheDocument();
    expect(container.querySelectorAll("img")).toHaveLength(0);
  });

  it("C22 : un pseudo piégé s'affiche comme texte dans le salon", async () => {
    session();
    stubSalon({ ...etat("attente"), players: [{ ...camille, pseudo: html }, yanis] });
    const { container } = render(<App />);
    expect(await screen.findByText(html)).toBeInTheDocument();
    expect(container.querySelectorAll("img")).toHaveLength(0);
  });

  it("critère 20 : une erreur réseau pendant le polling ne casse pas la page", async () => {
    session();
    vi.useFakeTimers();
    let panne = true;
    stubApi(async () => {
      if (panne) throw new TypeError("Failed to fetch");
      return reply(200, etat("attente", { me: camille }));
    });
    render(<App />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10);
    });
    panne = false;
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1100);
    });
    expect(screen.getByRole("heading", { name: "Salon d'attente" })).toBeInTheDocument();
    expect(localStorage.getItem("qltur-g:session")).not.toBeNull();
  });
});
