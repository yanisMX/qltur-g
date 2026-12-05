import { Check, Copy, Crown, Share2 } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { players as mockPlayers, roomCode as mockCode } from '@/mock'
import { Page, Title } from '@/pages/Layout'
import type { Player } from '@/session'

export function Choice({
  name,
  label,
  checked,
  onChange
}: {
  name: string
  label: string
  checked: boolean
  onChange: () => void
}) {
  return (
    <label className="flex min-h-12 cursor-pointer items-center justify-center rounded-xl bg-surface px-3 text-center font-medium border border-transparent transition-colors hover:bg-surface-2 has-[:checked]:border-primary has-[:checked]:bg-surface-2 has-[:checked]:text-primary has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary">
      <input type="radio" name={name} checked={checked} onChange={onChange} className="sr-only" />
      {label}
    </label>
  )
}

export const themes = [
  ['culture', 'Culture générale'],
  ['geographie', 'Géographie'],
  ['histoire', 'Histoire'],
  ['drapeaux', 'Drapeaux']
] as const

/** Les 4 thèmes proposés et le champ de thème libre : écrire choisit le thème libre. */
export function ThemePicker({
  theme,
  libre,
  onTheme,
  onLibre
}: {
  theme: string
  libre: string
  onTheme: (key: string) => void
  onLibre: (texte: string) => void
}) {
  return (
    <>
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-2 text-sm font-medium text-muted">Thème</legend>
        <div className="grid grid-cols-2 gap-2">
          {themes.map(([key, label]) => (
            <Choice
              key={key}
              name="theme"
              label={label}
              checked={!libre && theme === key}
              onChange={() => onTheme(key)}
            />
          ))}
        </div>
      </fieldset>
      <div className="flex flex-col gap-2">
        <label htmlFor="libre" className="text-sm font-medium text-muted">
          Ou un thème libre
        </label>
        <input
          id="libre"
          value={libre}
          maxLength={60}
          onChange={(e) => onLibre(e.target.value)}
          placeholder="Les volcans, le cinéma des années 80…"
          className="h-14 w-full rounded-xl bg-surface px-4 text-base placeholder:text-muted"
        />
      </div>
    </>
  )
}

const inviteUrl = (roomCode: string) => `${window.location.origin}/?code=${roomCode}`

/** Partage le lien d'invitation (feuille de partage du téléphone) ou copie le code. */
function ShareCode({ roomCode }: { roomCode: string }) {
  const [copied, setCopied] = useState(false)
  async function copy() {
    await navigator.clipboard?.writeText(roomCode)
    setCopied(true)
    window.setTimeout(() => setCopied(false), 2000)
  }
  async function share() {
    if (navigator.share) {
      await navigator
        .share({
          title: 'qltur-g',
          text: `Rejoins mon salon : ${roomCode}`,
          url: inviteUrl(roomCode)
        })
        .catch(() => {})
    } else {
      await copy()
    }
  }
  return (
    <div className="flex flex-col gap-3">
      <button
        type="button"
        onClick={copy}
        aria-label={`Code du salon ${roomCode.split('').join(' ')}. Toucher pour copier.`}
        className="-mx-2 flex w-fit items-center gap-3 rounded-xl px-2 text-left"
      >
        <span className="font-display text-6xl font-extrabold tracking-[0.05em] text-primary">
          {roomCode}
        </span>
        {copied ? (
          <Check aria-hidden size={22} className="text-success" />
        ) : (
          <Copy aria-hidden size={22} className="text-muted" />
        )}
      </button>
      <div className="flex items-center gap-4">
        <Button variant="outline" onClick={share}>
          <Share2 aria-hidden size={18} />
          Inviter
        </Button>
        <p role="status" className="text-sm text-muted">
          {copied ? 'Code copié.' : 'Ou dictez le code.'}
        </p>
      </div>
    </div>
  )
}

export function Room({
  code = mockCode,
  players = mockPlayers,
  me = { pseudo: 'Camille', host: true },
  generating = false,
  message,
  onLeave,
  onStart
}: {
  code?: string
  players?: Player[]
  me?: Player
  generating?: boolean
  message?: string | null
  onLeave?: () => void
  onStart?: (theme: string, count: number, custom?: string) => Promise<string | undefined>
}) {
  const [theme, setTheme] = useState<string>(themes[0][0])
  const [libre, setLibre] = useState('')
  const [count, setCount] = useState(10)
  const [launching, setLaunching] = useState(false)
  const [error, setError] = useState('')

  async function launch() {
    setError('')
    setLaunching(true)
    const custom = libre.trim()
    const refus = await (custom ? onStart?.('libre', count, custom) : onStart?.(theme, count))
    if (refus) setError(refus)
    setLaunching(false)
  }
  return (
    <Page exit="plain" onExit={onLeave}>
      <header className="flex flex-col gap-3">
        <Title>Salon d'attente</Title>
        <ShareCode roomCode={code} />
      </header>

      <section aria-labelledby="joueurs" className="flex flex-col gap-2">
        <h2 id="joueurs" className="text-sm font-medium text-muted">
          Joueurs ({players.length}/4)
        </h2>
        <ul aria-live="polite">
          {players.map((p) => (
            <li key={p.pseudo} className="flex min-h-12 items-center gap-3 text-lg">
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

      {me.host && (
        <section aria-labelledby="reglages" className="flex flex-col gap-6">
          <h2 id="reglages" className="sr-only">
            Réglages de l'hôte
          </h2>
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
          <Button size="lg" className="w-full" disabled={launching || generating} onClick={launch}>
            Lancer la partie
          </Button>
          {error && (
            <p role="alert" className="text-center text-sm text-danger">
              {error}
            </p>
          )}
        </section>
      )}
      <p role="status" className="min-h-5 text-center text-sm text-muted">
        {launching || generating ? 'Génération des questions…' : (message ?? '')}
      </p>
    </Page>
  )
}
