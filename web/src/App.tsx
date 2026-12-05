import { MotionConfig } from 'motion/react'
import { useCallback, useEffect, useState } from 'react'

import { Game } from '@/pages/Game'
import { Home } from '@/pages/Home'
import { Podium } from '@/pages/Podium'
import { Room } from '@/pages/Room'
import {
  authHeaders,
  clearSession,
  loadSession,
  post,
  saveSession,
  type RoomState,
  type Session
} from '@/session'

const routes: Record<string, React.ComponentType> = {
  '/salon': Room,
  '/partie': Game,
  '/classement': Podium
}

/** Le salon d'attente : interroge l'état du salon chaque seconde (polling). */
function LiveRoom({ session, onLeave }: { session: Session; onLeave: () => void }) {
  const [room, setRoom] = useState<RoomState | null>(null)

  useEffect(() => {
    let active = true
    async function refresh() {
      const response = await fetch(`/api/rooms/${session.code}`, {
        headers: authHeaders(session)
      })
      if (!active) return
      if (response.ok) setRoom((await response.json()) as RoomState)
      else if (response.status === 401 || response.status === 404) onLeave()
    }
    void refresh()
    const timer = window.setInterval(() => void refresh(), 1000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [session, onLeave])

  if (!room) return null
  return (
    <Room
      code={room.code}
      players={room.players}
      onLeave={() => {
        void post(`/api/rooms/${session.code}/leave`, undefined, session).then(onLeave)
      }}
    />
  )
}

export function App() {
  const [session, setSession] = useState<Session | null>(loadSession)
  const leave = useCallback(() => {
    clearSession()
    setSession(null)
  }, [])
  const Page = routes[window.location.pathname]

  let content: React.JSX.Element
  if (session) content = <LiveRoom session={session} onLeave={leave} />
  else if (Page) content = <Page />
  else
    content = (
      <Home
        onEnter={(s) => {
          saveSession(s)
          setSession(s)
        }}
      />
    )
  return <MotionConfig reducedMotion="user">{content}</MotionConfig>
}
