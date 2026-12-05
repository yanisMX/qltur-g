import { motion, useReducedMotion } from "motion/react";
import { useState } from "react";

import { question as q } from "@/mock";
import { Page } from "@/pages/Layout";

export function Game() {
  const reduce = useReducedMotion();
  const [picked, setPicked] = useState<number | null>(null);
  const urgent = q.secondsLeft <= 5;
  const revealed = picked !== null;
  const start = q.secondsLeft / q.duration;
  return (
    <Page>
      <div className="flex items-center justify-between text-sm text-muted">
        <span>
          Question {q.index}/{q.total} · {q.theme}
        </span>
        <span className="font-display text-2xl font-bold text-foreground tabular-nums">
          {q.secondsLeft} s
        </span>
      </div>
      <div
        role="progressbar"
        aria-label="Temps restant"
        aria-valuemin={0}
        aria-valuemax={q.duration}
        aria-valuenow={q.secondsLeft}
        className="h-4 overflow-hidden rounded-full bg-surface"
      >
        <motion.div
          className={`h-full w-full origin-left rounded-full ${urgent ? "bg-danger" : "bg-primary"}`}
          initial={{ scaleX: start }}
          animate={reduce ? { scaleX: start } : { scaleX: 0 }}
          transition={{ duration: q.secondsLeft, ease: "linear" }}
        />
      </div>

      <h1 className="font-display text-3xl font-extrabold leading-tight text-balance">{q.text}</h1>

      <div className="grid grid-cols-2 gap-3">
        {q.choices.map((c, i) => {
          const state = !revealed
            ? "border-line bg-surface hover:bg-surface-2"
            : i === q.answer
              ? "border-success bg-success text-primary-foreground"
              : i === picked
                ? "border-danger bg-danger text-primary-foreground"
                : "border-line bg-surface opacity-60";
          return (
            <button
              key={c}
              type="button"
              disabled={revealed}
              onClick={() => setPicked(i)}
              className={`flex min-h-28 items-center justify-center rounded-2xl border-2 p-3 text-center text-lg font-bold transition-colors ${state}`}
            >
              {c}
            </button>
          );
        })}
      </div>

      <p role="status" className="min-h-6 text-center text-muted">
        {revealed
          ? picked === q.answer
            ? "Bonne réponse ! +840 points"
            : `Raté. C'était : ${q.choices[q.answer]}`
          : "Une réponse est définitive."}
      </p>
    </Page>
  );
}
