import { motion, useReducedMotion } from "motion/react";

import { Button } from "@/components/ui/button";
import { players } from "@/mock";
import { Page, Title } from "@/pages/Layout";

export function Podium() {
  const reduce = useReducedMotion();
  const ranked = [...players].sort((a, b) => b.score - a.score);
  const total = ranked.length;
  return (
    <Page>
      <Title>Classement final</Title>
      <ol className="flex flex-col gap-3">
        {ranked.map((p, i) => {
          const first = i === 0;
          // Les rangs montent un à un, le gagnant en dernier.
          const delay = reduce ? 0 : (total - 1 - i) * 0.9;
          return (
            <motion.li
              key={p.pseudo}
              initial={reduce ? false : { opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay, duration: 0.5 }}
              className={`flex min-h-16 items-center gap-4 rounded-2xl px-4 ${
                first
                  ? "border-2 border-primary bg-surface-2 shadow-[0_0_40px_-8px_#ffb020]"
                  : "bg-surface"
              }`}
            >
              <span className={`font-display text-3xl font-extrabold ${first ? "text-primary" : "text-muted"}`}>
                {i + 1}
              </span>
              <span className="flex-1 text-lg font-semibold">{p.pseudo}</span>
              <span className="font-display text-xl font-bold tabular-nums">{p.score} pts</span>
            </motion.li>
          );
        })}
      </ol>
      <Button size="lg" className="w-full">
        Relancer une partie
      </Button>
      <p className="text-center text-sm text-muted">Les non-hôtes voient : En attente de l'hôte</p>
    </Page>
  );
}
