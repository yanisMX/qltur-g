import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Page, Title } from "@/pages/Layout";

const field =
  "h-14 w-full rounded-xl bg-surface px-4 text-base text-foreground placeholder:text-muted";

export function Home() {
  const [joining, setJoining] = useState(false);
  return (
    <Page className="justify-center">
      <header className="flex flex-col gap-3">
        <Title>qltur-g</Title>
        <p className="text-lg text-muted">Le quiz entre amis. Un code, un pseudo, c'est parti.</p>
      </header>

      <div className="flex flex-col gap-3">
        <label htmlFor="pseudo" className="text-sm font-medium text-muted">
          Votre pseudo
        </label>
        <input id="pseudo" className={field} placeholder="Ex. : Camille" maxLength={16} />
      </div>

      {joining ? (
        <div className="flex flex-col gap-3">
          <label htmlFor="code" className="text-sm font-medium text-muted">
            Code du salon
          </label>
          <input
            id="code"
            className={`${field} font-display text-2xl tracking-[0.3em] uppercase`}
            placeholder="K7M2QX"
            maxLength={6}
            autoCapitalize="characters"
            aria-describedby="code-erreur"
          />
          <p id="code-erreur" role="alert" className="text-sm text-danger">
            Salon introuvable. Vérifiez le code.
          </p>
          <Button size="lg" className="w-full">
            Rejoindre
          </Button>
          <Button size="lg" variant="ghost" className="w-full" onClick={() => setJoining(false)}>
            Plutôt créer un salon
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <Button size="lg" className="w-full">
            Créer un salon
          </Button>
          <Button size="lg" variant="ghost" className="w-full" onClick={() => setJoining(true)}>
            J'ai un code
          </Button>
        </div>
      )}
    </Page>
  );
}
