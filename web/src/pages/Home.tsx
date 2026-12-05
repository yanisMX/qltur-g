import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { Page, Title } from '@/pages/Layout'
import { post, type Session } from '@/session'

const field =
  'h-14 w-full rounded-xl bg-surface px-4 text-base text-foreground placeholder:text-muted'

export function Home({ onEnter }: { onEnter?: (session: Session) => void }) {
  // Un lien d'invitation /?code=XXXXXX ouvre directement le formulaire, code prérempli.
  const invited = (new URLSearchParams(window.location.search).get('code') ?? '')
    .toUpperCase()
    .replace(/[^A-HJ-NP-Z2-9]/g, '')
    .slice(0, 6)
  const [joining, setJoining] = useState(invited !== '')
  const [pseudo, setPseudo] = useState('')
  const [code, setCode] = useState(invited)
  const [error, setError] = useState('')

  async function enter(url: string) {
    if (!pseudo.trim()) {
      setError('Choisissez un pseudo.')
      return
    }
    const result = await post(url, { pseudo })
    if (result.ok) onEnter?.({ code: result.data.code, token: result.data.token })
    else setError(result.message)
  }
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
        <input
          id="pseudo"
          className={field}
          placeholder="Ex. : Camille"
          maxLength={16}
          value={pseudo}
          onChange={(e) => setPseudo(e.target.value)}
        />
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
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            aria-describedby="code-erreur"
          />
          {error && (
            <p id="code-erreur" role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}
          <Button size="lg" className="w-full" onClick={() => enter(`/api/rooms/${encodeURIComponent(code)}/join`)}>
            Rejoindre
          </Button>
          <Button size="lg" variant="ghost" className="w-full" onClick={() => setJoining(false)}>
            Plutôt créer un salon
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {error && (
            <p role="alert" className="text-sm text-danger">
              {error}
            </p>
          )}
          <Button size="lg" className="w-full" onClick={() => enter('/api/rooms')}>
            Créer un salon
          </Button>
          <Button size="lg" variant="ghost" className="w-full" onClick={() => setJoining(true)}>
            J'ai un code
          </Button>
        </div>
      )}
    </Page>
  )
}
