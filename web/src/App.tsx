import { MotionConfig } from 'motion/react'
import { useCallback, useState } from 'react'

import { Game } from '@/pages/Game'
import { Home } from '@/pages/Home'
import { Podium } from '@/pages/Podium'
import { Room } from '@/pages/Room'
import { useRoom } from '@/useRoom'
import {
  clearSession,
  loadSession,
  post,
  saveSession,
  type Session
} from '@/session'

const routes: Record<string, React.ComponentType> = {
  '/salon': Room,
  '/partie': Game,
  '/classement': Podium
}

/** Choisit la page selon l'état du salon (classement : le salon, en attendant le ticket 03). */
function LiveRoom({ session, onLeave }: { session: Session; onLeave: () => void }) {
  const room = useRoom(session, onLeave)
  if (!room) return null
  const leave = () => {
    void post(`/api/rooms/${session.code}/leave`, undefined, session).then(onLeave)
  }
  if (room.state === 'question' || room.state === 'revelation') {
    return <Game room={room} session={session} onLeave={leave} />
  }
  return (
    <Room
      code={room.code}
      players={room.players}
      me={room.me}
      generating={room.state === 'generation'}
      message={room.message}
      onLeave={leave}
      onStart={async (theme, count) => {
        const result = await post(`/api/rooms/${session.code}/start`, { theme, count }, session)
        return result.ok ? undefined : result.message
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
