import { useEffect, useState } from 'react'

import { authHeaders, type RoomState, type Session } from '@/session'

/** Le seul polling : l'état du salon chaque seconde. Une erreur réseau est ignorée. */
export function useRoom(session: Session, onLeave: () => void): RoomState | null {
  const [room, setRoom] = useState<RoomState | null>(null)

  useEffect(() => {
    let active = true
    async function refresh() {
      try {
        const response = await fetch(`/api/rooms/${session.code}`, {
          headers: authHeaders(session)
        })
        if (!active) return
        if (response.ok) setRoom((await response.json()) as RoomState)
        else if (response.status === 401 || response.status === 404) onLeave()
      } catch {
        // réseau coupé : le sondage suivant réessaie
      }
    }
    void refresh()
    const timer = window.setInterval(() => void refresh(), 1000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [session, onLeave])

  return room
}
