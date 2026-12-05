/**
 * Ticket 05 : thème libre côté front (critères 3, 4, 5, 6), API simulée (fetch).
 * Contrat : le champ « Ou un thème libre » (zone de texte, 60 caractères au plus) n'existe que
 * pour l'hôte, dans le salon d'attente et au classement. Écrire dans le champ choisit le thème
 * libre (aucune radio de thème cochée) ; cocher une radio de thème vide le champ. Le lancement
 * envoie POST /start {theme: "libre", count, custom_theme}. Un champ vide envoie {theme, count}.
 * Au classement, le champ est prérempli depuis settings.custom_theme quand settings.theme vaut
 * « libre ». La ligne du joueur courant porte « vous » dans son nom accessible (aria-label), pas
 * dans son texte : le texte des lignes reste identique sur tous les appareils.
 */
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "@/App";
import {
  camille,
  classement,
  leo,
  nora,
  relance,
  reply,
  session,
  startPosts,
  stubApi,
  stubMotion,
} from "@/classement-helpers";

beforeEach(() => {
  localStorage.clear();
  window.history.pushState({}, "", "/");
  stubMotion(true);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function attente(moi: { pseudo: string; host: boolean }) {
  return {
    code: "K7M2QX",
    state: "attente",
    me: { pseudo: moi.pseudo, host: moi.host },
    players: [camille, nora].map((p) => ({ pseudo: p.pseudo, host: p.host })),
    settings: { theme: null, count: null, custom_theme: null },
    message: null,
    question: null,
    ranking: null,
  };
}

const champ = () => screen.getByRole("textbox", { name: /thème libre/i });
const corps = (api: ReturnType<typeof stubApi>) =>
  JSON.parse(String((startPosts(api)[0][1] as RequestInit).body));

async function salle(moi = camille, courant: () => unknown = () => attente(moi)) {
  session();
  const api = stubApi(courant, () => reply(200, relance));
  render(<App />);
  await screen.findByRole("heading", { name: "Salon d'attente" });
  return api;
}

describe("champ de thème libre dans le salon", () => {
  it("critère 5 : l'hôte voit le champ de thème libre, actif, limité à 60 caractères", async () => {
    await salle();
    expect(champ()).toBeEnabled();
    expect(champ()).toHaveAttribute("maxlength", "60");
  });

  it("critère 5 : un joueur non hôte ne voit pas le champ de thème libre", async () => {
    await salle(nora);
    expect(screen.queryByRole("textbox", { name: /thème libre/i })).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/thème libre/i)).not.toBeInTheDocument();
  });

  it("critère 3 : un thème libre écrit part avec le lancement et ouvre la partie", async () => {
    // L'App suit le sondage : après le POST, le serveur simulé renvoie la partie ouverte.
    let lance = false;
    const api = await salle(camille, () => (lance ? relance : attente(camille)));
    await userEvent.type(champ(), "Les volcans");
    for (const radio of screen.getAllByRole("radio", { name: /Culture|Géographie|Histoire|Drapeaux/ }))
      expect(radio).not.toBeChecked();
    await userEvent.click(screen.getByRole("button", { name: "Lancer la partie" }));
    expect(corps(api)).toEqual({ theme: "libre", count: 10, custom_theme: "Les volcans" });
    lance = true;
    expect(
      await screen.findByText("Qui a bâti cette pyramide ?", {}, { timeout: 3000 }),
    ).toBeInTheDocument();
  });

  it("critère 4 : le thème libre est limité à 60 caractères à la saisie", async () => {
    await salle();
    await userEvent.type(champ(), "x".repeat(70));
    expect((champ() as HTMLInputElement).value).toHaveLength(60);
  });

  it("critère 3 : un champ vide envoie le thème proposé choisi, sans thème libre", async () => {
    const api = await salle();
    await userEvent.click(screen.getByRole("radio", { name: "Histoire" }));
    await userEvent.click(screen.getByRole("button", { name: "Lancer la partie" }));
    expect(corps(api)).toEqual({ theme: "histoire", count: 10 });
  });

  it("critère 3 : choisir une radio après avoir écrit un thème libre le remplace", async () => {
    const api = await salle();
    await userEvent.type(champ(), "Les volcans");
    await userEvent.click(screen.getByRole("radio", { name: "Géographie" }));
    expect(champ()).toHaveValue("");
    await userEvent.click(screen.getByRole("button", { name: "Lancer la partie" }));
    expect(corps(api)).toEqual({ theme: "geographie", count: 10 });
  });

  it("critère 6 : un thème refusé affiche le message de refus et la partie ne démarre pas", async () => {
    session();
    const api = stubApi(
      () => attente(camille),
      () => reply(422, { detail: "Thème refusé : Contraire à l'éthique" }),
    );
    render(<App />);
    await screen.findByRole("heading", { name: "Salon d'attente" });
    await userEvent.type(champ(), "un sujet douteux");
    await userEvent.click(screen.getByRole("button", { name: "Lancer la partie" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Thème refusé : Contraire à l'éthique");
    expect(screen.getByRole("heading", { name: "Salon d'attente" })).toBeInTheDocument();
    expect(champ()).toHaveValue("un sujet douteux");
    expect(startPosts(api)).toHaveLength(1);
  });
});

describe("champ de thème libre au classement", () => {
  it("critère 5 : l'hôte voit le champ au classement, pas un joueur non hôte", async () => {
    session();
    stubApi(() => classement(nora));
    const { unmount } = render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    expect(screen.queryByRole("textbox", { name: /thème libre/i })).not.toBeInTheDocument();
    unmount();
    stubApi(() => classement(camille));
    render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    expect(champ()).toBeEnabled();
  });

  it("critère 3 : le thème libre courant préremplit le champ et « Relancer » l'envoie", async () => {
    session();
    const api = stubApi(
      () =>
        classement(camille, {
          settings: { theme: "libre", count: 5, custom_theme: "Les volcans" },
        }),
      () => reply(200, relance),
    );
    render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    expect(champ()).toHaveValue("Les volcans");
    for (const radio of screen.getAllByRole("radio", { name: /Culture|Géographie|Histoire|Drapeaux/ }))
      expect(radio).not.toBeChecked();
    await userEvent.click(screen.getByRole("button", { name: "Relancer une partie" }));
    expect(corps(api)).toEqual({ theme: "libre", count: 5, custom_theme: "Les volcans" });
  });

  it("critère 3 : au classement, un thème proposé laisse le champ vide", async () => {
    session();
    const api = stubApi(() => classement(camille), () => reply(200, relance));
    render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    expect(champ()).toHaveValue("");
    await userEvent.click(screen.getByRole("button", { name: "Relancer une partie" }));
    expect(corps(api)).toEqual({ theme: "drapeaux", count: 10 });
  });

  it("critère 6 : au classement, un thème libre refusé affiche le refus et le classement reste", async () => {
    session();
    stubApi(
      () => classement(camille),
      () => reply(422, { detail: "Thème refusé : non" }),
    );
    render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    await userEvent.type(champ(), "refusé");
    await userEvent.click(screen.getByRole("button", { name: "Relancer une partie" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Thème refusé : non");
    expect(screen.getByRole("heading", { name: "Classement final" })).toBeInTheDocument();
  });
});

describe("marqueur « vous » au classement (reprise de la revue 03-1)", () => {
  it("la ligne du joueur courant porte « vous » dans son nom accessible, les autres non", async () => {
    session();
    stubApi(() => classement(nora));
    const { container } = render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    const lignes = within(container).getAllByRole("listitem");
    const miennes = lignes.filter((li) => /vous/i.test(li.getAttribute("aria-label") ?? ""));
    expect(miennes).toHaveLength(1);
    expect(miennes[0].textContent).toContain("Nora");
    expect(miennes[0].textContent).not.toMatch(/vous/i);
  });

  it("le marqueur « vous » suit le joueur, même s'il est dernier", async () => {
    session();
    stubApi(() => classement(leo));
    const { container } = render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    const miennes = within(container)
      .getAllByRole("listitem")
      .filter((li) => /vous/i.test(li.getAttribute("aria-label") ?? ""));
    expect(miennes).toHaveLength(1);
    expect(miennes[0].textContent).toContain("Léo");
  });
});
