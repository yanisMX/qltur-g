import { MotionConfig } from 'motion/react'
import { useCallback, useState } from 'react'

import { Game } from '@/pages/Game'
import { Home } from '@/pages/Home'
import { Podium } from '@/pages/Podium'
import { Room } from '@/pages/Room'
import { useRoom } from '@/useRoom'
import { clearSession, loadSession, post, saveSession, type Session } from '@/session'

const routes: Record<string, React.ComponentType> = {
  '/salon': Room,
  '/partie': Game,
  '/classement': Podium
}

/** Choisit la page selon l'état du salon . */
function LiveRoom({ session, onLeave }: { session: Session; onLeave: () => void }) {
  const room = useRoom(session, onLeave)
  if (!room) return null
  const leave = () => {
    void post(`/api/rooms/${session.code}/leave`, undefined, session).then(onLeave)
  }
  if (room.state === 'question' || room.state === 'revelation') {
    return <Game room={room} session={session} onLeave={leave} />
  }
  const start = async (theme: string, count: number, custom?: string) => {
    const corps = custom ? { theme, count, custom_theme: custom } : { theme, count }
    const result = await post(`/api/rooms/${session.code}/start`, corps, session)
    return result.ok ? undefined : result.message
  }
  if (room.state === 'classement') return <Podium room={room} onLeave={leave} onStart={start} />
  return (
    <Room
      code={room.code}
      players={room.players}
      me={room.me}
      generating={room.state === 'generation'}
      message={room.message}
      onLeave={leave}
      onStart={start}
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
