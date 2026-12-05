// Session du joueur : le jeton opaque, gardé dans localStorage, rend sa place après un rechargement.
const KEY = 'qltur-g:session'

export type Session = { code: string; token: string }
export type Player = { pseudo: string; host: boolean }
export type RoomState = { code: string; state: string; me: Player; players: Player[] }

export function loadSession(): Session | null {
  const raw = localStorage.getItem(KEY)
  return raw ? (JSON.parse(raw) as Session) : null
}

export const saveSession = (s: Session) => localStorage.setItem(KEY, JSON.stringify(s))
export const clearSession = () => localStorage.removeItem(KEY)

export const authHeaders = (s: Session) => ({ Authorization: `Bearer ${s.token}` })

/** Appelle l'API ; renvoie le message de refus du serveur en cas d'erreur. */
export async function post(
  url: string,
  body?: unknown,
  session?: Session
): Promise<{ ok: true; data: Session } | { ok: false; message: string }> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(session ? authHeaders(session) : {}) },
    body: body === undefined ? undefined : JSON.stringify(body)
  })
  if (response.ok) {
    const data = response.status === 204 ? null : await response.json()
    return { ok: true, data: data as Session }
  }
  const detail = (await response.json().catch(() => ({}))) as { detail?: unknown }
  return {
    ok: false,
    message: typeof detail.detail === 'string' ? detail.detail : 'Une erreur est survenue.'
  }
}
