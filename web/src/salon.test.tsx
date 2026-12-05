/**
 * Ticket 01 : accueil et salon, API simulée (fetch).
 * Contrat : POST /api/rooms, POST /api/rooms/{code}/join, GET /api/rooms/{code},
 * POST /api/rooms/{code}/leave, jeton Bearer. Session gardée dans
 * localStorage["qltur-g:session"] = {"code": "...", "token": "..."}.
 */
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "@/App";

type Player = { pseudo: string; host: boolean };
const host: Player = { pseudo: "Camille", host: true };
const guest: Player = { pseudo: "Yanis", host: false };

function roomState(players: Player[], me: Player = host) {
  return { code: "K7M2QX", state: "attente", me, players };
}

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

function startSession() {
  localStorage.setItem("qltur-g:session", JSON.stringify({ code: "K7M2QX", token: "tok-1" }));
}

beforeEach(() => {
  localStorage.clear();
  window.history.pushState({}, "", "/");
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("accueil", () => {
  it("critère 1 : créer un salon affiche le code et l'hôte", async () => {
    const api = stubApi(async (url, init) => {
      if (url === "/api/rooms" && init?.method === "POST") {
        return reply(201, { code: "K7M2QX", token: "tok-1", pseudo: "Camille", host: true });
      }
      return reply(200, roomState([host]));
    });
    const user = userEvent.setup();
    render(<App />);
    await user.type(screen.getByLabelText("Votre pseudo"), "Camille");
    await user.click(screen.getByRole("button", { name: "Créer un salon" }));
    expect(
      await screen.findByRole("heading", { level: 1, name: "Salon d'attente" }),
    ).toBeInTheDocument();
    expect(screen.getByText("K7M2QX")).toBeInTheDocument();
    expect(screen.getByText("Hôte")).toBeInTheDocument();
    const post = api.mock.calls.find(([url]) => String(url) === "/api/rooms");
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({ pseudo: "Camille" });
    expect(JSON.parse(localStorage.getItem("qltur-g:session") ?? "{}")).toEqual({
      code: "K7M2QX",
      token: "tok-1",
    });
  });

  it("critère 2 : le code et un pseudo donnent accès au salon", async () => {
    const api = stubApi(async (url) => {
      if (url === "/api/rooms/K7M2QX/join") {
        return reply(200, { code: "K7M2QX", token: "tok-2", pseudo: "Yanis", host: false });
      }
      return reply(200, roomState([host, guest], guest));
    });
    const user = userEvent.setup();
    render(<App />);
    await user.type(screen.getByLabelText("Votre pseudo"), "Yanis");
    await user.click(screen.getByRole("button", { name: "J'ai un code" }));
    await user.type(screen.getByLabelText("Code du salon"), "k7m2qx");
    await user.click(screen.getByRole("button", { name: "Rejoindre" }));
    expect(await screen.findByRole("heading", { name: "Salon d'attente" })).toBeInTheDocument();
    expect(screen.getAllByRole("listitem")).toHaveLength(2);
    const join = api.mock.calls.find(([url]) => String(url) === "/api/rooms/K7M2QX/join");
    expect(JSON.parse(String(join?.[1]?.body))).toEqual({ pseudo: "Yanis" });
  });

  it.each([
    [404, "Salon introuvable"],
    [409, "Salon complet"],
    [409, "Pseudo déjà pris"],
    [409, "Partie en cours"],
  ])("critère 3 : le refus %i « %s » s'affiche", async (status, detail) => {
    stubApi(async () => reply(status, { detail }));
    const user = userEvent.setup();
    render(<App />);
    await user.type(screen.getByLabelText("Votre pseudo"), "Yanis");
    await user.click(screen.getByRole("button", { name: "J'ai un code" }));
    await user.type(screen.getByLabelText("Code du salon"), "K7M2QX");
    await user.click(screen.getByRole("button", { name: "Rejoindre" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(detail);
    expect(screen.queryByRole("heading", { name: "Salon d'attente" })).not.toBeInTheDocument();
  });

  it("critère 22 : le lien /?code=XXXXXX préremplit le code", () => {
    window.history.pushState({}, "", "/?code=K7M2QX");
    render(<App />);
    expect(screen.getByLabelText("Code du salon")).toHaveValue("K7M2QX");
  });
});

describe("salon", () => {
  it("critère 20 : recharger la page remet le joueur dans son salon", async () => {
    startSession();
    const api = stubApi(async () => reply(200, roomState([host, guest], guest)));
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Salon d'attente" })).toBeInTheDocument();
    expect(screen.getByText("Yanis")).toBeInTheDocument();
    const [url, init] = api.mock.calls[0];
    expect(String(url)).toBe("/api/rooms/K7M2QX");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer tok-1");
  });

  it("critère 20 : un jeton refusé ramène à l'accueil", async () => {
    startSession();
    stubApi(async () => reply(401, { detail: "Jeton invalide" }));
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: "qltur-g" })).toBeInTheDocument();
    expect(localStorage.getItem("qltur-g:session")).toBeNull();
  });

  it("critère 2 : la liste des joueurs suit l'état par polling chaque seconde", async () => {
    startSession();
    vi.useFakeTimers();
    let players = [host];
    stubApi(async () => reply(200, roomState(players)));
    render(<App />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10);
    });
    expect(screen.getAllByRole("listitem")).toHaveLength(1);
    players = [host, guest];
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1100);
    });
    expect(screen.getAllByRole("listitem")).toHaveLength(2);
    expect(screen.getByText("Yanis")).toBeInTheDocument();
  });

  it("critère 22 : Inviter partage le lien /?code=XXXXXX", async () => {
    startSession();
    stubApi(async () => reply(200, roomState([host])));
    const share = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "share", { value: share, configurable: true });
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Inviter" }));
    expect(share).toHaveBeenCalledTimes(1);
    const shared = (share.mock.calls[0] as unknown as [{ url: string }])[0];
    expect(shared.url).toBe(`${window.location.origin}/?code=K7M2QX`);
    Reflect.deleteProperty(navigator, "share");
  });

  it("critère 22 : sans feuille de partage, Inviter copie le code", async () => {
    startSession();
    stubApi(async () => reply(200, roomState([host])));
    const writeText = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    Object.defineProperty(navigator, "share", { value: undefined, configurable: true });
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Inviter" }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith("K7M2QX"));
  });

  it("critère 22 : le bouton de copie copie le code", async () => {
    startSession();
    stubApi(async () => reply(200, roomState([host])));
    const writeText = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: /Code du salon/ }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith("K7M2QX"));
  });

  it("critère 23 : Quitter prévient l'API, efface la session et ramène à l'accueil", async () => {
    startSession();
    const api = stubApi(async (_url, init) => {
      if (init?.method === "POST") return Promise.resolve(new Response(null, { status: 204 }));
      return reply(200, roomState([host, guest], guest));
    });
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByText("Quitter"));
    expect(await screen.findByRole("heading", { level: 1, name: "qltur-g" })).toBeInTheDocument();
    const leave = api.mock.calls.find(([url]) => String(url) === "/api/rooms/K7M2QX/leave");
    expect(leave?.[1]?.method).toBe("POST");
    expect(new Headers(leave?.[1]?.headers).get("Authorization")).toBe("Bearer tok-1");
    expect(localStorage.getItem("qltur-g:session")).toBeNull();
  });
});

describe("accessibilité mobile", () => {
  it("critère 21 : les contrôles du salon font au moins 44 px", async () => {
    startSession();
    stubApi(async () => reply(200, roomState([host])));
    render(<App />);
    await screen.findByRole("heading", { name: "Salon d'attente" });
    // 11 = 44 px dans l'échelle Tailwind ; un chiffre à 3 ou 4 caractères (h-14, min-h-12) passe.
    const tall = /(^|\s)(min-)?h-(1[1-9]|[2-9]\d)(\s|$)|text-[5-9]xl/;
    const controls = [
      ...screen.getAllByRole("button"),
      ...screen.getAllByRole("textbox"),
      screen.getByText("Quitter"),
    ];
    for (const control of controls) {
      const own = control.closest("label, a, button, input") ?? control;
      const classes = [own, ...own.querySelectorAll("*")].map((el) => el.className).join(" ");
      expect(classes, own.textContent ?? "").toMatch(tall);
    }
    // jsdom ne mesure pas la mise en page : le défilement horizontal se juge sur la colonne.
    const column = screen.getByRole("main");
    expect(column.className).toMatch(/max-w-md/);
    expect(column.className).not.toMatch(/overflow-x-scroll|w-\[\d{4,}px\]/);
    expect(within(column).getAllByRole("listitem")).toHaveLength(1);
  });

  it("critère 21 : les couleurs du thème respectent le contraste WCAG AA", () => {
    const css = readFileSync(join(import.meta.dirname, "index.css"), "utf8");
    const token = (name: string) => {
      const match = css.match(new RegExp(`--color-${name}:\\s*#([0-9a-f]{6})`, "i"));
      if (!match) throw new Error(`jeton ${name} introuvable`);
      return match[1];
    };
    const luminance = (hex: string) => {
      const [r, g, b] = [0, 2, 4].map((i) => {
        const c = parseInt(hex.slice(i, i + 2), 16) / 255;
        return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const ratio = (a: string, b: string) => {
      const [hi, lo] = [luminance(token(a)), luminance(token(b))].sort((x, y) => y - x);
      return (hi + 0.05) / (lo + 0.05);
    };
    for (const text of ["foreground", "muted", "primary", "danger", "success"]) {
      for (const ground of ["background", "surface"]) {
        expect(ratio(text, ground), `${text} sur ${ground}`).toBeGreaterThanOrEqual(4.5);
      }
    }
    expect(ratio("primary-foreground", "primary")).toBeGreaterThanOrEqual(4.5);
  });
});

describe("accueil : constats de revue", () => {
  it.each([[""], ["   "]])(
    "critère 3 : le pseudo %j donne un message clair dans role=alert",
    async (pseudo) => {
      stubApi(async () => reply(422, { detail: [{ loc: ["body", "pseudo"], msg: "too short" }] }));
      const user = userEvent.setup();
      render(<App />);
      if (pseudo) await user.type(screen.getByLabelText("Votre pseudo"), pseudo);
      await user.click(screen.getByRole("button", { name: "Créer un salon" }));
      const alert = await screen.findByRole("alert");
      expect(alert).toHaveTextContent(/pseudo/i);
      expect(alert).not.toHaveTextContent("Une erreur est survenue");
    },
  );

  it.each([
    ["K7M2QXZZZZ"],
    ["K7!M2QXOI"],
    ["K7M2QX/../admin"],
  ])("critère 22 : le code %j de ?code= est coupé à 6 caractères autorisés", async (raw) => {
    window.history.pushState({}, "", `/?code=${encodeURIComponent(raw)}`);
    const api = stubApi(async () =>
      reply(200, { code: "K7M2QX", token: "tok-2", pseudo: "Yanis", host: false }),
    );
    const user = userEvent.setup();
    render(<App />);
    expect(screen.getByLabelText("Code du salon")).toHaveValue("K7M2QX");
    await user.type(screen.getByLabelText("Votre pseudo"), "Yanis");
    await user.click(screen.getByRole("button", { name: "Rejoindre" }));
    expect(String(api.mock.calls[0][0])).toBe("/api/rooms/K7M2QX/join");
  });
});
