import { Crown } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { players, roomCode, themes } from "@/mock";
import { Page, Title } from "@/pages/Layout";

function Choice({ name, label, checked, onChange }: {
  name: string;
  label: string;
  checked: boolean;
  onChange: () => void;
}) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center justify-center rounded-xl border border-line bg-surface px-3 text-center font-medium has-[:checked]:border-primary has-[:checked]:bg-surface-2 has-[:checked]:text-primary has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-primary">
      <input type="radio" name={name} checked={checked} onChange={onChange} className="sr-only" />
      {label}
    </label>
  );
}

export function Room() {
  const [theme, setTheme] = useState(themes[0]);
  const [count, setCount] = useState(10);
  return (
    <Page>
      <header className="flex flex-col gap-3">
        <Title>Salon d'attente</Title>
        <p className="text-muted">Dictez ce code à vos amis.</p>
        <p
          aria-label={`Code du salon ${roomCode.split("").join(" ")}`}
          className="rounded-2xl border border-primary bg-surface py-4 text-center font-display text-5xl font-extrabold tracking-[0.25em] text-primary"
        >
          {roomCode}
        </p>
      </header>

      <section aria-labelledby="joueurs" className="flex flex-col gap-3">
        <h2 id="joueurs" className="font-display text-xl font-bold">
          Joueurs ({players.length}/4)
        </h2>
        <ul className="flex flex-col gap-2" aria-live="polite">
          {players.map((p) => (
            <li key={p.pseudo} className="flex min-h-12 items-center gap-3 rounded-xl bg-surface px-4">
              <span className="flex-1 font-medium">{p.pseudo}</span>
              {p.host && (
                <span className="flex items-center gap-1 text-sm text-primary">
                  <Crown aria-hidden size={16} /> Hôte
                </span>
              )}
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="reglages" className="flex flex-col gap-4">
        <h2 id="reglages" className="font-display text-xl font-bold">
          Réglages de l'hôte
        </h2>
        <fieldset className="flex flex-col gap-2">
          <legend className="mb-2 text-sm font-medium text-muted">Thème</legend>
          <div className="grid grid-cols-2 gap-2">
            {themes.map((t) => (
              <Choice key={t} name="theme" label={t} checked={theme === t} onChange={() => setTheme(t)} />
            ))}
          </div>
        </fieldset>
        <div className="flex flex-col gap-2">
          <label htmlFor="libre" className="text-sm font-medium text-muted">
            Ou un thème libre
          </label>
          <input
            id="libre"
            maxLength={60}
            placeholder="Les volcans, le cinéma des années 90…"
            className="h-12 w-full rounded-xl border border-line bg-surface px-4 text-base placeholder:text-muted"
          />
        </div>
        <fieldset>
          <legend className="mb-2 text-sm font-medium text-muted">Nombre de questions</legend>
          <div className="grid grid-cols-3 gap-2">
            {[5, 10, 15].map((n) => (
              <Choice key={n} name="nombre" label={String(n)} checked={count === n} onChange={() => setCount(n)} />
            ))}
          </div>
        </fieldset>
        <Button size="lg" className="w-full">
          Lancer la partie
        </Button>
        <p role="status" className="text-center text-sm text-muted">
          Génération des questions…
        </p>
      </section>
    </Page>
  );
}
