import { Check, Lock, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState } from "react";

import { me as mockMe, players as mockPlayers, question as q } from "@/mock";
import { Page } from "@/pages/Layout";
import { post, type RoomState, type Session } from "@/session";

const LETTERS = ["A", "B", "C", "D"];
const DURATION_S = 15;
const URGENT_S = 5;
const THEMES: Record<string, string> = {
  culture: "Culture générale",
  geographie: "Géographie",
  histoire: "Histoire",
  drapeaux: "Drapeaux",
};
const fmt = (n: number) => n.toLocaleString("fr-FR");

// Maquette : la page sans serveur (`/partie`) montre une question en cours.
const mockRoom: RoomState = {
  code: "K7M2QX",
  state: "question",
  me: { pseudo: mockMe, host: false },
  players: mockPlayers.map((p) => ({ ...p, answered: false })),
  settings: { theme: "drapeaux", count: q.total, custom_theme: null },
  question: {
    index: q.index - 1,
    total: q.total,
    text: q.text,
    choices: q.choices,
    flag: q.flag,
    remaining_ms: q.secondsLeft * 1000,
    answered_count: 0,
    my_choice: null,
    correct: null,
  },
};

/** Temps restant en ms : le serveur le donne à chaque sondage, le client décompte entre deux. */
function useRemaining(ms: number, frozen: boolean) {
  const [left, setLeft] = useState(ms);
  useEffect(() => {
    setLeft(ms);
    if (frozen) return;
    const end = Date.now() + ms;
    const id = window.setInterval(() => setLeft(Math.max(0, end - Date.now())), 100);
    return () => window.clearInterval(id);
  }, [ms, frozen]);
  return frozen ? 0 : left;
}

export function Game({
  room = mockRoom,
  session,
  onLeave,
}: {
  room?: RoomState;
  session?: Session;
  onLeave?: () => void;
}) {
  const question = room.question!;
  const revealed = room.state === "revelation";
  // Le choix local couvre le temps entre le clic et le sondage suivant.
  const [sent, setSent] = useState<{ index: number; choice: number } | null>(null);
  const mine = sent?.index === question.index ? sent.choice : null;
  const picked = revealed ? question.my_choice : (question.my_choice ?? mine);
  const left = useRemaining(question.remaining_ms, revealed);
  const locked = picked !== null && !revealed;
  const seconds = Math.ceil(left / 1000);
  const urgent = !revealed && seconds <= URGENT_S;
  // Texte long : 4 lignes. Sinon grille 2×2 dès 360 px de large.
  const long = question.choices.some((c) => c.length > 18);
  const score = room.players.find((p) => p.pseudo === room.me.pseudo)?.score ?? 0;

  function pick(i: number) {
    if (picked !== null || revealed) return;
    setSent({ index: question.index, choice: i });
    if (session) {
      const sentIndex = question.index;
      void post(`/api/rooms/${session.code}/answer`, { question: sentIndex, choice: i }, session)
        .then((r) => {
          if (!r.ok) setSent((s) => (s?.index === sentIndex ? null : s));
        })
        .catch(() => setSent((s) => (s?.index === sentIndex ? null : s)));
    }
  }

  // Ordinateur : touches 1 à 4.
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (!e.ctrlKey && !e.metaKey && !e.altKey && /^[1-4]$/.test(e.key)) pick(Number(e.key) - 1);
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
        aria-valuemax={DURATION_S}
        aria-valuenow={seconds}
        aria-valuetext={`${seconds} secondes`}
        className="fixed inset-x-0 top-0 z-10 h-2.5 bg-surface"
      >
        <div
          className={`h-full origin-left transition-[transform,background-color] duration-100 ease-linear ${
            urgent ? "bg-danger" : "bg-primary"
          }`}
          style={{
            transform: `scaleX(${left / (DURATION_S * 1000)})`,
            boxShadow: `0 2px 14px ${urgent ? "rgb(255 90 95 / .55)" : "rgb(255 176 32 / .5)"}`,
          }}
        />
      </div>

      <Page
        light={revealed ? "normal" : "dim"}
        exit="confirm"
        onExit={onLeave}
        className="h-svh gap-5 pt-7 pb-6"
      >
        <div className="flex shrink-0 items-center justify-between">
          <div className="flex flex-col">
            <span className="text-sm font-medium text-muted">
              Question {question.index + 1}/{question.total}
              {room.settings?.theme && ` · ${THEMES[room.settings.theme] ?? ""}`}
            </span>
            <span className="text-sm text-muted">
              <span>{room.me.pseudo}</span> · <span>{fmt(score)} pts</span>
            </span>
          </div>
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
          {question.flag && (
            <span
              aria-hidden
              className="text-[7rem] leading-none drop-shadow-[0_10px_24px_rgb(0_0_0/0.5)]"
            >
              {question.flag}
            </span>
          )}
          <h1 className="font-display text-3xl font-extrabold leading-tight text-balance">
            {question.text}
          </h1>
        </div>

        <div
          className={`grid min-h-0 max-h-[26rem] flex-1 auto-rows-fr gap-3 ${
            long ? "grid-cols-1" : "grid-cols-1 min-[360px]:grid-cols-2"
          }`}
        >
          {question.choices.map((c, i) => (
            <Answer
              key={i}
              letter={LETTERS[i]}
              label={c}
              state={stateOf(i, picked, revealed, question.correct)}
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
                picked === question.correct ? (
                  <span className="text-success">C'est juste !</span>
                ) : (
                  <span className="text-muted">
                    {picked === null ? "Temps écoulé." : "Raté."} C'était{" "}
                    {question.correct !== null && question.choices[question.correct]}.
                  </span>
                )
              ) : locked ? (
                <span className="text-muted">
                  <Lock aria-hidden size={16} className="mr-1.5 inline text-primary" />
                  Réponse verrouillée · {question.answered_count}/{room.players.length} ont répondu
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

function stateOf(
  i: number,
  picked: number | null,
  revealed: boolean,
  correct: number | null,
): AnswerState {
  if (!revealed) {
    if (picked === null) return "open";
    return i === picked ? "locked-mine" : "locked-other";
  }
  if (i === correct) return "right";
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
