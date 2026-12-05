import { Crown } from "lucide-react";
import { animate, AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { me, players } from "@/mock";
import { Page, Title } from "@/pages/Layout";

const EASE = [0.25, 1, 0.5, 1] as const;
const STEP_MS = 900; // un rang toutes les 0,9 s
const HUSH_MS = 1300; // la pause dans la pénombre avant le gagnant
const fmt = (n: number) => n.toLocaleString("fr-FR");

// Maquette : `?vue=invite` montre ce que voit un joueur qui n'est pas l'hôte.
const isHost = new URLSearchParams(window.location.search).get("vue") !== "invite";

function useCountUp(to: number, run: boolean) {
  const [value, setValue] = useState(run ? 0 : to);
  useEffect(() => {
    if (!run) return;
    const controls = animate(0, to, {
      duration: 1.4,
      ease: EASE,
      onUpdate: (v) => setValue(Math.round(v)),
    });
    return () => controls.stop();
  }, [to, run]);
  return value;
}

export function Podium() {
  const reduce = useReducedMotion() ?? false;
  const ranked = [...players].sort((a, b) => b.score - a.score);
  const [winner, ...others] = ranked;
  // Étapes : 0 = rien, 1..n = rangs révélés du dernier au 2e, puis le gagnant, puis la fin.
  const last = others.length + 2;
  const [step, setStep] = useState(reduce ? last : 0);

  useEffect(() => {
    if (step >= last) return;
    const wait = step === others.length ? HUSH_MS : step === others.length + 1 ? 1600 : STEP_MS;
    const id = window.setTimeout(() => setStep((s) => s + 1), step === 0 ? 400 : wait);
    return () => window.clearTimeout(id);
  }, [step, last, others.length]);

  const shownOthers = others.filter((_, i) => others.length - i <= step); // le 4e d'abord
  const winnerShown = step > others.length;
  const done = step >= last;
  const score = useCountUp(winner.score, winnerShown && !reduce);

  return (
    <Page light={winnerShown ? "flare" : "dim"} exit="plain" className="gap-7">
      <Title>Classement final</Title>

      <div aria-live="polite" className="flex min-h-56 flex-col justify-end">
        <AnimatePresence mode="wait">
          {step === others.length && !winnerShown && (
            <motion.p
              key="hush"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.4 }}
              className="pb-16 text-center font-display text-2xl font-bold text-muted"
            >
              Et la victoire revient à…
            </motion.p>
          )}
          {winnerShown && (
            <motion.section
              key="winner"
              aria-label={`Gagnant : ${winner.pseudo}, ${fmt(winner.score)} points`}
              initial={reduce ? false : { opacity: 0, scale: 0.92, filter: "blur(8px)" }}
              animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
              transition={{ duration: 0.7, ease: EASE }}
              className="spotlight flex flex-col items-center gap-1 rounded-3xl px-4 pt-6 pb-5 text-center"
            >
              <Crown aria-hidden size={30} strokeWidth={2} className="text-primary" />
              <p className="font-display text-6xl font-extrabold leading-none text-balance">
                {winner.pseudo}
              </p>
              <p className="mt-2 font-display text-2xl font-bold text-primary tabular-nums">
                {fmt(score)} <span className="text-lg">points</span>
              </p>
              {winner.pseudo === me && (
                <p className="text-sm font-semibold text-primary">C'est vous !</p>
              )}
            </motion.section>
          )}
        </AnimatePresence>
      </div>

      <ol className="flex flex-col gap-2" aria-label="Autres rangs">
        <AnimatePresence initial={false}>
          {shownOthers.map((p) => {
            const rank = ranked.indexOf(p) + 1;
            const mine = p.pseudo === me;
            return (
              <motion.li
                key={p.pseudo}
                layout={!reduce}
                initial={reduce ? false : { opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45, ease: EASE }}
                className={`flex min-h-14 items-center gap-4 rounded-2xl px-4 ${mine ? "bg-surface-2" : "bg-surface/70"}`}
              >
                <span className="w-6 font-display text-2xl font-extrabold text-muted tabular-nums">
                  {rank}
                </span>
                <span className="flex-1 text-lg font-semibold">
                  {p.pseudo}
                  {mine && <span className="ml-2 text-sm font-medium text-primary">vous</span>}
                </span>
                <span className="font-display text-lg font-bold tabular-nums">
                  {fmt(p.score)} pts
                </span>
              </motion.li>
            );
          })}
        </AnimatePresence>
      </ol>

      <div className="mt-auto min-h-14">
        <AnimatePresence>
          {done && (
            <motion.div
              initial={reduce ? false : { opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4, ease: EASE }}
            >
              {isHost ? (
                <Button size="lg" className="w-full">
                  Relancer une partie
                </Button>
              ) : (
                <p
                  role="status"
                  className="flex min-h-14 items-center justify-center gap-2 text-muted"
                >
                  <span
                    aria-hidden
                    className="size-2 animate-pulse rounded-full bg-primary motion-reduce:animate-none"
                  />
                  En attente de l'hôte…
                </p>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </Page>
  );
}
