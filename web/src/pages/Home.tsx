import { Button } from "@/components/ui/button";
import { Page, Title } from "@/pages/Layout";

const field =
  "h-12 w-full rounded-xl border border-line bg-surface px-4 text-base text-foreground placeholder:text-muted";

export function Home() {
  return (
    <Page>
      <header className="flex flex-col gap-3 pt-8">
        <Title>qltur-g</Title>
        <p className="text-lg text-muted">
          Le quiz de culture générale entre amis. Un code, un pseudo, et c'est parti.
        </p>
      </header>

      <section aria-labelledby="creer" className="flex flex-col gap-3">
        <h2 id="creer" className="font-display text-xl font-bold">
          Lancer une partie
        </h2>
        <label htmlFor="pseudo-creer" className="text-sm font-medium text-muted">
          Votre pseudo
        </label>
        <input id="pseudo-creer" className={field} placeholder="Camille" maxLength={16} />
        <Button size="lg" className="w-full">
          Créer un salon
        </Button>
      </section>

      <div role="separator" className="flex items-center gap-3 text-sm text-muted">
        <span className="h-px flex-1 bg-line" />
        ou
        <span className="h-px flex-1 bg-line" />
      </div>

      <section aria-labelledby="rejoindre" className="flex flex-col gap-3">
        <h2 id="rejoindre" className="font-display text-xl font-bold">
          Rejoindre un salon
        </h2>
        <label htmlFor="code" className="text-sm font-medium text-muted">
          Code du salon
        </label>
        <input
          id="code"
          className={`${field} font-display text-2xl tracking-[0.3em] uppercase`}
          placeholder="K7M2QX"
          maxLength={6}
          autoCapitalize="characters"
        />
        <label htmlFor="pseudo-rejoindre" className="text-sm font-medium text-muted">
          Votre pseudo
        </label>
        <input id="pseudo-rejoindre" className={field} placeholder="Yanis" maxLength={16} />
        <Button size="lg" variant="outline" className="w-full">
          Rejoindre
        </Button>
        <p role="alert" className="text-sm text-danger">
          Salon introuvable. Vérifiez le code.
        </p>
      </section>
    </Page>
  );
}
