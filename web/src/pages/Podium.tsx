import { Crown } from 'lucide-react'
import { animate, AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { useEffect, useState } from 'react'

import { Button } from '@/components/ui/button'
import { me as mockMe, players as mockPlayers } from '@/mock'
import { Page, Title } from '@/pages/Layout'
import { Choice, ThemePicker, themes } from '@/pages/Room'
import type { RoomState } from '@/session'

const EASE = [0.25, 1, 0.5, 1] as const
const STEP_MS = 900 // un rang toutes les 0,9 s
const HUSH_MS = 1300 // la pause dans la pénombre avant le gagnant
const fmt = (n: number) => n.toLocaleString('fr-FR')

// Maquette (sans salon) : `?vue=invite` montre ce que voit un joueur qui n'est pas l'hôte.
const mockRoom: RoomState = {
  code: 'K7M2QX',
  state: 'classement',
  me: {
    pseudo: mockMe,
    host: new URLSearchParams(window.location.search).get('vue') !== 'invite'
  },
  players: [],
  settings: { theme: 'drapeaux', count: 10, custom_theme: null },
  ranking: [...mockPlayers]
    .sort((a, b) => b.score - a.score)
    .map((p, i) => ({ rank: i + 1, pseudo: p.pseudo, score: p.score }))
}

function useCountUp(to: number, run: boolean) {
  const [value, setValue] = useState(run ? 0 : to)
  useEffect(() => {
    if (!run) return
    const controls = animate(0, to, {
      duration: 1.4,
      ease: EASE,
      onUpdate: (v) => setValue(Math.round(v))
    })
    return () => controls.stop()
  }, [to, run])
  return value
}

export function Podium({
  room = mockRoom,
  onLeave,
  onStart
}: {
  room?: RoomState
  onLeave?: () => void
  onStart?: (theme: string, count: number, custom?: string) => Promise<string | undefined>
}) {
  const reduce = useReducedMotion() ?? false
  const me = room.me.pseudo
  const isHost = room.me.host
  const ranked = room.ranking ?? []
  const [winner, ...others] = ranked
  const courant = room.settings?.theme
  const [theme, setTheme] = useState(courant && courant !== 'libre' ? courant : themes[0][0])
  const [libre, setLibre] = useState(courant === 'libre' ? (room.settings?.custom_theme ?? '') : '')
  const [count, setCount] = useState(room.settings?.count ?? 10)
  const [launching, setLaunching] = useState(false)
  const [error, setError] = useState('')

  // Le marqueur « vous » est un ::after et un aria-label : le texte des lignes reste le même partout.
  const VOUS =
    "after:ml-2 after:text-sm after:font-medium after:text-primary after:content-['vous']"
  const label = (r: { rank: number; pseudo: string; score: number }) =>
    `${r.rank}, ${r.pseudo}, ${fmt(r.score)} points${r.pseudo === me ? ', vous' : ''}`

  async function relaunch() {
    setError('')
    setLaunching(true)
    const custom = libre.trim()
    const refus = await (custom ? onStart?.('libre', count, custom) : onStart?.(theme, count))
    if (refus) setError(refus)
    setLaunching(false)
  }
  // Étapes : 0 = rien, 1..n = rangs révélés du dernier au 2e, puis le gagnant, puis la fin.
  const last = others.length + 2
  const [step, setStep] = useState(reduce ? last : 0)

  useEffect(() => {
    if (step >= last) return
    const wait = step === others.length ? HUSH_MS : step === others.length + 1 ? 1600 : STEP_MS
    const id = window.setTimeout(() => setStep((s) => s + 1), step === 0 ? 400 : wait)
    return () => window.clearTimeout(id)
  }, [step, last, others.length])

  const shownOthers = others.filter((_, i) => others.length - i <= step) // le dernier d'abord
  const winnerShown = !!winner && step > others.length
  const done = step >= last
  const score = useCountUp(winner?.score ?? 0, winnerShown && !reduce)

  return (
    <Page light={winnerShown ? 'flare' : 'dim'} exit="plain" onExit={onLeave} className="gap-7">
      <Title>Classement final</Title>

      <div aria-live="polite" className="flex min-h-56 flex-col justify-end">
        <AnimatePresence initial={false}>
          {step === others.length && !winnerShown && (
            <motion.p
              key="hush"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.4 }}
              className="pb-4 text-center font-display text-2xl font-bold text-muted"
            >
              Et la victoire revient à…
            </motion.p>
          )}
        </AnimatePresence>
        <ol className="flex flex-col gap-2" aria-label="Classement">
          <AnimatePresence initial={false}>
            {winnerShown && (
              <motion.li
                key={winner.pseudo}
                aria-label={label(winner)}
                initial={reduce ? false : { opacity: 0, scale: 0.92, filter: 'blur(8px)' }}
                animate={{ opacity: 1, scale: 1, filter: 'blur(0px)' }}
                transition={{ duration: 0.7, ease: EASE }}
                className="spotlight flex flex-col items-center gap-1 rounded-3xl px-4 pt-6 pb-5 text-center"
              >
                <Crown aria-hidden size={30} strokeWidth={2} className="text-primary" />
                <p className="font-display text-6xl font-extrabold leading-none text-balance">
                  <span className="sr-only">{winner.rank} </span>
                  <span className={winner.pseudo === me ? VOUS : undefined}>{winner.pseudo}</span>
                </p>
                <p className="mt-2 font-display text-2xl font-bold text-primary tabular-nums">
                  {fmt(reduce ? winner.score : score)} <span className="text-lg">points</span>
                </p>
              </motion.li>
            )}
            {shownOthers.map((p) => {
              const mine = p.pseudo === me
              return (
                <motion.li
                  key={p.pseudo}
                  layout={!reduce}
                  aria-current={mine ? 'true' : undefined}
                  aria-label={label(p)}
                  initial={reduce ? false : { opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.45, ease: EASE }}
                  className={`flex min-h-14 items-center gap-4 rounded-2xl px-4 ${mine ? 'bg-surface-2' : 'bg-surface/70'}`}
                >
                  <span className="w-6 font-display text-2xl font-extrabold text-muted tabular-nums">
                    {p.rank}
                  </span>
                  <span className={`flex-1 text-lg font-semibold ${mine ? VOUS : ''}`}>
                    {p.pseudo}
                  </span>
                  <span className="font-display text-lg font-bold tabular-nums">
                    {fmt(p.score)} pts
                  </span>
                </motion.li>
              )
            })}
          </AnimatePresence>
        </ol>
      </div>

      <div className="mt-auto flex min-h-14 flex-col gap-4">
        {done &&
          (isHost ? (
            <>
              <ThemePicker
                theme={theme}
                libre={libre}
                onTheme={(key) => {
                  setTheme(key)
                  setLibre('')
                }}
                onLibre={setLibre}
              />
              <fieldset>
                <legend className="mb-2 text-sm font-medium text-muted">Nombre de questions</legend>
                <div className="grid grid-cols-3 gap-2">
                  {[5, 10, 15].map((n) => (
                    <Choice
                      key={n}
                      name="nombre"
                      label={String(n)}
                      checked={count === n}
                      onChange={() => setCount(n)}
                    />
                  ))}
                </div>
              </fieldset>
              <Button size="lg" className="w-full" disabled={launching} onClick={relaunch}>
                Relancer une partie
              </Button>
              {error && (
                <p role="alert" className="text-center text-sm text-danger">
                  {error}
                </p>
              )}
            </>
          ) : (
            <p role="status" className="flex min-h-14 items-center justify-center gap-2 text-muted">
              <span
                aria-hidden
                className="size-2 animate-pulse rounded-full bg-primary motion-reduce:animate-none"
              />
              En attente de l'hôte…
            </p>
          ))}
      </div>
    </Page>
  )
}
