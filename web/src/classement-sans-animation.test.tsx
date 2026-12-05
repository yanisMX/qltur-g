/**
 * Ticket 03 : classement final, relance par l'hôte, avec `prefers-reduced-motion: reduce`
 * (tout s'affiche d'un coup, sans pause). API simulée (fetch).
 * Contrat : état `classement` -> page Podium (titre « Classement final », un `<ol>` de `<li>`
 * rang + pseudo + score). Hôte : réglages (radios de thème, de nombre) et bouton
 * « Relancer une partie » qui envoie POST /api/rooms/{code}/start {theme, count}.
 * Non-hôte : « En attente de l'hôte », aucun bouton de relance.
 */
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "@/App";
import {
  camille,
  classement,
  nora,
  ranking,
  relance,
  reply,
  session,
  startPosts,
  stubApi,
  stubMotion,
  yanis,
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

async function ouvrir() {
  render(<App />);
  await screen.findByRole("heading", { name: "Classement final" });
}

const lignes = () => screen.getAllByRole("listitem").map((li) => li.textContent ?? "");

describe("classement final", () => {
  it("critère 13 : tous les joueurs voient pseudos, scores et rangs, gagnant compris", async () => {
    session();
    stubApi(() => classement(nora));
    await ouvrir();
    const rows = lignes();
    expect(rows).toHaveLength(4);
    ranking.forEach((r, i) => {
      expect(rows[i]).toContain(String(r.rank));
      expect(rows[i]).toContain(r.pseudo);
      expect(rows[i]).toContain(String(r.score));
    });
  });

  it("critère 13 : les ex aequo gardent le même rang affiché", async () => {
    session();
    const egaux = [
      { rank: 1, pseudo: "Camille", score: 900 },
      { rank: 1, pseudo: "Nora", score: 900 },
      { rank: 3, pseudo: "Yanis", score: 450 },
    ];
    stubApi(() => classement(nora, { ranking: egaux }));
    await ouvrir();
    const rows = lignes();
    expect(rows[0]).toMatch(/^1/);
    expect(rows[1]).toMatch(/^1/);
    expect(rows[2]).toMatch(/^3/);
  });

  it("critère 26 : sous prefers-reduced-motion, rien n'est différé ni annoncé par une pause", async () => {
    session();
    stubApi(() => classement(nora));
    await ouvrir();
    expect(screen.getAllByRole("listitem")).toHaveLength(4);
    expect(screen.queryByText(/victoire revient/i)).not.toBeInTheDocument();
  });

  it("critère 14 : un non-hôte voit « En attente de l'hôte » et aucun bouton de relance", async () => {
    session();
    const api = stubApi(() => classement(nora));
    await ouvrir();
    expect(screen.getByText(/En attente de l'hôte/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Relancer/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("radio")).not.toBeInTheDocument();
    expect(startPosts(api)).toHaveLength(0);
  });

  it("critère 14 : l'hôte relance avec les réglages courants (même thème, même nombre)", async () => {
    session();
    let courant: unknown = classement(camille);
    const api = stubApi(
      () => courant,
      () => {
        courant = relance;
        return reply(200, relance);
      },
    );
    await ouvrir();
    expect(screen.queryByText(/En attente de l'hôte/)).not.toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Drapeaux" })).toBeChecked();
    expect(screen.getByRole("radio", { name: "10" })).toBeChecked();
    await userEvent.click(screen.getByRole("button", { name: "Relancer une partie" }));
    const posts = startPosts(api);
    expect(posts).toHaveLength(1);
    expect(JSON.parse(String((posts[0][1] as RequestInit).body))).toEqual({
      theme: "drapeaux",
      count: 10,
    });
    expect(await screen.findByText("Qui a bâti cette pyramide ?")).toBeInTheDocument();
  });

  it("critère 14 : l'hôte change le thème et le nombre de questions avant de relancer", async () => {
    session();
    let courant: unknown = classement(camille);
    const api = stubApi(
      () => courant,
      () => {
        courant = relance;
        return reply(200, relance);
      },
    );
    await ouvrir();
    await userEvent.click(screen.getByRole("radio", { name: "Histoire" }));
    await userEvent.click(screen.getByRole("radio", { name: "5" }));
    await userEvent.click(screen.getByRole("button", { name: "Relancer une partie" }));
    const posts = startPosts(api);
    expect(JSON.parse(String((posts[0][1] as RequestInit).body))).toEqual({
      theme: "histoire",
      count: 5,
    });
  });

  it("critère 14 : un refus du serveur à la relance s'affiche et le classement reste", async () => {
    session();
    stubApi(
      () => classement(camille),
      () => reply(429, { detail: "Limite atteinte, revenez demain" }),
    );
    await ouvrir();
    await userEvent.click(screen.getByRole("button", { name: "Relancer une partie" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Limite atteinte, revenez demain");
    expect(screen.getByRole("heading", { name: "Classement final" })).toBeInTheDocument();
  });

  it("critère 15 : deux appareils voient le même classement, puis l'hôte relance", async () => {
    session();
    let courant: unknown = classement(camille);
    stubApi(
      () => courant,
      () => {
        courant = { ...relance, me: { pseudo: "Camille", host: true } };
        return reply(200, courant);
      },
    );
    const { unmount } = render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    const hote = lignes();
    unmount();
    courant = classement(yanis);
    render(<App />);
    await screen.findByRole("heading", { name: "Classement final" });
    expect(lignes()).toEqual(hote);
    expect(screen.getByText(/En attente de l'hôte/)).toBeInTheDocument();
    unmount();
    courant = classement(camille);
    render(<App />);
    await userEvent.click(await screen.findByRole("button", { name: "Relancer une partie" }));
    expect(await screen.findByText("Qui a bâti cette pyramide ?")).toBeInTheDocument();
  });

  it("critère 15 : un joueur qui attend passe à la question dès que l'hôte a relancé", async () => {
    session();
    let courant: unknown = classement(yanis);
    vi.useFakeTimers({ shouldAdvanceTime: true });
    stubApi(() => courant);
    render(<App />);
    await screen.findByText(/En attente de l'hôte/);
    courant = { ...relance, me: { pseudo: "Yanis", host: false } };
    expect(await screen.findByText("Qui a bâti cette pyramide ?", {}, { timeout: 3000 })).toBeInTheDocument();
    vi.useRealTimers();
  });
});

describe("page classement : rendu", () => {
  it("C22 : un pseudo piégé s'affiche comme texte dans le classement", async () => {
    session();
    const html = "<img src=x onerror=alert(1)>";
    stubApi(() => classement(nora, { ranking: [{ rank: 1, pseudo: html, score: 5 }] }));
    const { container } = render(<App />);
    expect(await screen.findByText(html, { exact: false })).toBeInTheDocument();
    expect(container.querySelectorAll("img")).toHaveLength(0);
    expect(within(container).getAllByRole("listitem")).toHaveLength(1);
  });
});
