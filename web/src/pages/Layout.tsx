import { X } from 'lucide-react'
import type { ReactNode } from 'react'

type Light = 'dim' | 'normal' | 'flare'

/**
 * Une page du plateau. `light` règle le projecteur selon le moment ;
 * `exit` affiche la sortie vers l'accueil (avec confirmation pendant une partie).
 */
export function Page({
  children,
  className = '',
  light = 'normal',
  exit,
  onExit
}: {
  children: ReactNode
  className?: string
  light?: Light
  exit?: 'plain' | 'confirm'
  onExit?: () => void
}) {
  return (
    <main
      data-light={light}
      className={`stage mx-auto flex min-h-svh w-full max-w-md flex-col gap-8 px-6 py-10 ${className}`}
    >
      {exit && <ExitLink confirm={exit === 'confirm'} onExit={onExit} />}
      {children}
    </main>
  )
}

function ExitLink({ confirm, onExit }: { confirm: boolean; onExit?: () => void }) {
  return (
    <a
      href="/"
      onClick={(e) => {
        if (confirm && !window.confirm('Quitter la partie ? Votre score sera perdu.')) {
          e.preventDefault()
        } else if (onExit) {
          e.preventDefault()
          onExit()
        }
      }}
      className="-my-3 -ml-2 inline-flex min-h-11 w-fit shrink-0 items-center gap-1.5 rounded-lg px-2 text-sm font-medium text-muted transition-colors hover:text-foreground"
    >
      <X aria-hidden size={18} strokeWidth={2.25} />
      Quitter
    </a>
  )
}

export function Title({ children }: { children: ReactNode }) {
  return <h1 className="font-display text-4xl font-extrabold text-balance">{children}</h1>
}
