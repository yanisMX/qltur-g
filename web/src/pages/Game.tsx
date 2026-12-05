import { Check, Lock, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useState } from "react";

import { question as q } from "@/mock";
import { Page } from "@/pages/Layout";

const LETTERS = ["A", "B", "C", "D"];
const URGENT_S = 5;
// Texte long : 4 lignes. Sinon grille 2×2 dès 360 px de large.
const long = q.choices.some((c) => c.length > 18);

// Maquette : `?etat=verrouille` ou `?etat=revele` montre directement ces états.
function initialState(): { picked: number | null; over: boolean } {
  const etat = new URLSearchParams(window.location.search).get("etat");
  if (etat === "verrouille") return { picked: q.answer, over: false };
  if (etat === "revele") return { picked: q.answer, over: true };
  return { picked: null, over: false };
}

/** Temps restant en ms, recalculé depuis l'échéance (fournie par le serveur en vrai). */
function useRemaining(seconds: number, frozen: boolean) {
  const deadline = useMemo(() => Date.now() + seconds * 1000, [seconds]);
  const [left, setLeft] = useState(seconds * 1000);
  useEffect(() => {
    if (frozen) return;
    const id = window.setInterval(() => setLeft(Math.max(0, deadline - Date.now())), 100);
    return () => window.clearInterval(id);
  }, [deadline, frozen]);
  return frozen ? 0 : left;
}

export function Game() {
  const init = useMemo(initialState, []);
  const [picked, setPicked] = useState<number | null>(init.picked);
  const [pickedAt, setPickedAt] = useState<number>(q.secondsLeft * 1000);
  const left = useRemaining(q.secondsLeft, init.over);
  const revealed = left === 0;
  const locked = picked !== null && !revealed;
  const seconds = Math.ceil(left / 1000);
  const urgent = !revealed && seconds <= URGENT_S;
  const points = Math.round(500 + (500 * pickedAt) / (q.duration * 1000));

  function pick(i: number) {
    if (picked !== null || revealed) return;
    setPicked(i);
    setPickedAt(left);
  }

  // Ordinateur : touches 1 à 4 ou A à D.
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const k = e.key.toUpperCase();
      const i = "1234".includes(k) ? Number(k) - 1 : LETTERS.indexOf(k);
      if (i >= 0 && i < q.choices.length) pick(i);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <>
      {/* La signature : la barre du chrono, bord à bord, en haut du plateau. */}
      <div
        role="progressbar"
        aria-label="Temps restant"
        aria-valuemin={0}
        aria-valuemax={q.duration}
        aria-valuenow={seconds}
        aria-valuetext={`${seconds} secondes`}
        className="fixed inset-x-0 top-0 z-10 h-2.5 bg-surface"
      >
        <div
          className={`h-full origin-left transition-[transform,background-color] duration-100 ease-linear ${
            urgent ? "bg-danger" : "bg-primary"
          }`}
          style={{
            transform: `scaleX(${left / (q.duration * 1000)})`,
            boxShadow: `0 2px 14px ${urgent ? "rgb(255 90 95 / .55)" : "rgb(255 176 32 / .5)"}`,
          }}
        />
      </div>

      <Page light={revealed ? "normal" : "dim"} exit="confirm" className="h-svh gap-5 pt-7 pb-6">
        <div className="flex shrink-0 items-center justify-between">
          <span className="text-sm font-medium text-muted">
            Question {q.index}/{q.total} · {q.theme}
          </span>
          <span
            aria-hidden
            className={`font-display text-4xl font-extrabold tabular-nums ${
              urgent ? "heartbeat text-danger" : "text-foreground"
            } ${revealed ? "invisible" : ""}`}
          >
            {seconds}
          </span>
        </div>

        <div className="flex shrink-0 flex-col items-center gap-3 text-center">
          {q.flag && (
            <span
              aria-hidden
              className="text-[7rem] leading-none drop-shadow-[0_10px_24px_rgb(0_0_0/0.5)]"
            >
              {q.flag}
            </span>
          )}
          <h1 className="font-display text-3xl font-extrabold leading-tight text-balance">
            {q.text}
          </h1>
        </div>

        <div
          className={`grid min-h-0 max-h-[26rem] flex-1 auto-rows-fr gap-3 ${
            long ? "grid-cols-1" : "grid-cols-1 min-[360px]:grid-cols-2"
          }`}
        >
          {q.choices.map((c, i) => (
            <Answer
              key={c}
              letter={LETTERS[i]}
              label={c}
              state={stateOf(i, picked, revealed)}
              onPick={() => pick(i)}
            />
          ))}
        </div>

        <p role="status" aria-live="polite" className="min-h-7 shrink-0 text-center font-medium">
          <AnimatePresence mode="wait" initial={false}>
            <motion.span
              key={revealed ? "r" : locked ? "l" : "a"}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.2, ease: [0.25, 1, 0.5, 1] }}
              className="inline-flex items-center gap-2"
            >
              {revealed ? (
                picked === q.answer ? (
                  <span className="text-success">
                    Bonne réponse :{" "}
                    <strong className="font-display text-xl tabular-nums">+{points}</strong> points
                  </span>
                ) : (
                  <span className="text-muted">
                    {picked === null ? "Temps écoulé." : "Raté."} C'était {q.choices[q.answer]}.
                  </span>
                )
              ) : locked ? (
                <span className="text-muted">
                  <Lock aria-hidden size={16} className="mr-1.5 inline text-primary" />
                  Réponse verrouillée · {q.locked + 1}/{q.seats} ont répondu
                </span>
              ) : (
                <span className="text-muted">Plus vous répondez vite, plus vous marquez.</span>
              )}
            </motion.span>
          </AnimatePresence>
        </p>
      </Page>
    </>
  );
}

type AnswerState = "open" | "locked-mine" | "locked-other" | "right" | "wrong-mine" | "other";

function stateOf(i: number, picked: number | null, revealed: boolean): AnswerState {
  if (!revealed) {
    if (picked === null) return "open";
    return i === picked ? "locked-mine" : "locked-other";
  }
  if (i === q.answer) return "right";
  if (i === picked) return "wrong-mine";
  return "other";
}

const look: Record<AnswerState, string> = {
  open: "bg-surface hover:bg-surface-2 active:scale-[.97] cursor-pointer",
  "locked-mine": "bg-surface-2 ring-3 ring-primary",
  "locked-other": "bg-surface/60 text-muted",
  right: "bg-success text-primary-foreground",
  "wrong-mine": "bg-danger text-primary-foreground",
  other: "bg-surface/60 text-muted",
};

function Answer({
  letter,
  label,
  state,
  onPick,
}: {
  letter: string;
  label: string;
  state: AnswerState;
  onPick: () => void;
}) {
  const tag =
    state === "right"
      ? "Bonne réponse"
      : state === "wrong-mine"
        ? "Votre choix"
        : state === "locked-mine"
          ? "Votre choix"
          : null;
  const Icon =
    state === "right" ? Check : state === "wrong-mine" ? X : state === "locked-mine" ? Lock : null;
  const onColor = state === "right" || state === "wrong-mine";
  return (
    <button
      type="button"
      disabled={state !== "open"}
      aria-pressed={state === "locked-mine" || state === "wrong-mine" ? true : undefined}
      onClick={onPick}
      className={`relative flex min-h-16 flex-col items-center justify-center gap-1 rounded-2xl border border-white/6 px-3 py-4 text-center shadow-[0_10px_24px_-12px_rgb(0_0_0/0.8)] transition-[transform,background-color,color] duration-200 ease-[cubic-bezier(.25,1,.5,1)] disabled:cursor-default ${look[state]}`}
    >
      <span
        aria-hidden
        className={`absolute top-2.5 left-3 font-display text-sm font-bold ${onColor ? "text-primary-foreground/70" : "text-primary"}`}
      >
        {letter}
      </span>
      <span className="font-display text-2xl font-bold text-balance">{label}</span>
      {tag && Icon && (
        <span className="inline-flex items-center gap-1 text-sm font-semibold">
          <Icon aria-hidden size={16} strokeWidth={2.5} />
          {tag}
        </span>
      )}
    </button>
  );
}
