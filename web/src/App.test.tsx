import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "@/App";
import { Game } from "@/pages/Game";
import { Home } from "@/pages/Home";
import { Podium } from "@/pages/Podium";
import { Room } from "@/pages/Room";

describe("maquette", () => {
  it("accueil : titre et action de création", () => {
    render(<Home />);
    expect(screen.getByRole("heading", { level: 1, name: "qltur-g" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Créer un salon" })).toBeInTheDocument();
  });
  it("salon : titre et liste des joueurs", () => {
    render(<Room />);
    expect(screen.getByRole("heading", { level: 1, name: "Salon d'attente" })).toBeInTheDocument();
    expect(screen.getAllByRole("listitem")).toHaveLength(4);
  });
  it("partie : question et 4 choix", () => {
    render(<Game />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Quel pays");
    expect(screen.getAllByRole("button")).toHaveLength(4);
  });
  it("classement : titre et rangs", () => {
    render(<Podium />);
    expect(screen.getByRole("heading", { level: 1, name: "Classement final" })).toBeInTheDocument();
  });
  it("App affiche l'accueil par défaut", () => {
    render(<App />);
    expect(screen.getByRole("heading", { name: "qltur-g" })).toBeInTheDocument();
  });
});
