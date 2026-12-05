/**
 * Ticket 03 : révélation animée du classement (sans `prefers-reduced-motion`).
 * Contrat : en état `classement`, l'App affiche la page Podium, titre « Classement final ».
 * Le classement est une liste (`<ol>`) dont chaque `<li>` contient rang, pseudo et score ;
 * les rangs apparaissent du dernier au 2e, puis une pause d'environ 1 s, puis le gagnant.
 * L'état de la révélation survit aux sondages (un GET chaque seconde).
 */
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "@/App";
import { camille, classement, ranking, session, stubApi, stubMotion } from "@/classement-helpers";

beforeEach(() => {
  localStorage.clear();
  window.history.pushState({}, "", "/");
  stubMotion(false);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const visible = (pseudo: string) =>
  screen.queryAllByRole("listitem").some((li) => li.textContent?.includes(pseudo));

describe("révélation du classement", () => {
  it("critère 26 : les rangs montent du dernier au 2e, une pause d'environ 1 s, puis le gagnant", async () => {
    session();
    vi.useFakeTimers();
    stubApi(() => classement(camille));
    render(<App />);
    const vu = new Map<string, number>();
    let t = 0;
    for (; t <= 10000; t += 50) {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(50);
      });
      for (const { pseudo } of ranking) if (!vu.has(pseudo) && visible(pseudo)) vu.set(pseudo, t);
    }
    expect([...vu.keys()]).toEqual(["Léo", "Yanis", "Nora", "Camille"]);
    const pause = (vu.get("Camille") ?? 0) - (vu.get("Nora") ?? 0);
    expect(pause).toBeGreaterThanOrEqual(800);
    expect(pause).toBeLessThanOrEqual(2000);
    // Le sondage chaque seconde ne relance pas la révélation : tout reste affiché à la fin.
    expect(screen.getAllByRole("listitem")).toHaveLength(4);
  });

  it("critère 13 : au début de la révélation, le gagnant n'est pas encore affiché", async () => {
    session();
    vi.useFakeTimers();
    stubApi(() => classement(camille));
    render(<App />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByRole("heading", { name: "Classement final" })).toBeInTheDocument();
    expect(visible("Camille")).toBe(false);
  });
});
