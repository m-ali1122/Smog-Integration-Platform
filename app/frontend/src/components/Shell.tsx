import { useState, type FormEvent } from 'react'
import { NavLink, Outlet, useNavigate, Link } from 'react-router-dom'
import { Network, Quote, BookOpen, LineChart, Terminal, Info, Search } from 'lucide-react'
import clsx from 'clsx'

const NAV = [
  { to: '/app/graph', label: 'Graph', icon: Network },
  { to: '/app/evidence', label: 'Evidence', icon: Quote },
  { to: '/app/papers', label: 'Papers', icon: BookOpen },
  { to: '/app/data', label: 'Data', icon: LineChart },
  { to: '/app/query', label: 'Query', icon: Terminal },
  { to: '/app/about', label: 'About', icon: Info },
]

export function Logo({ dark }: { dark?: boolean }) {
  return (
    <Link to="/" className="flex shrink-0 items-center gap-2 whitespace-nowrap font-semibold tracking-tight">
      <svg width="22" height="22" viewBox="0 0 32 32" aria-hidden><circle cx="16" cy="16" r="14" fill="#b4531f" /><circle cx="11" cy="13" r="4" fill="#fff" opacity=".85" /><circle cx="21" cy="20" r="5" fill="#fff" opacity=".6" /></svg>
      <span className={dark ? 'text-white' : 'text-ink'}>Smog-KG</span>
    </Link>
  )
}

export default function Shell() {
  const nav = useNavigate()
  const [q, setQ] = useState('')
  const go = (e: FormEvent) => { e.preventDefault(); if (q.trim()) nav(`/app/graph?q=${encodeURIComponent(q.trim())}`) }
  return (
    <div className="flex h-full flex-col bg-surface-alt">
      <header className="flex shrink-0 items-center gap-3 border-b border-line bg-white px-4 py-2.5">
        <Logo />
        <form onSubmit={go} className="relative ml-2 min-w-0 max-w-md grow">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search concepts, e.g. crop burning" aria-label="Global search" className="input !rounded-full !bg-surface-alt !pl-9" />
        </form>
        <span className="hidden grow md:block" />
        <Link to="/" className="hidden text-sm text-ink-muted hover:text-ink md:block">Overview</Link>
      </header>
      <div className="flex min-h-0 grow flex-col md:flex-row">
        <nav className="flex shrink-0 gap-1 overflow-x-auto border-b border-line bg-white px-2 py-1.5 md:w-44 md:flex-col md:border-b-0 md:border-r md:px-3 md:py-4" aria-label="Platform">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to} className={({ isActive }) => clsx('flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium', isActive ? 'bg-accent-soft text-accent' : 'text-ink-soft hover:bg-surface-alt')}>
              <n.icon size={16} />{n.label}
            </NavLink>
          ))}
        </nav>
        <main className="min-h-0 min-w-0 grow overflow-hidden"><Outlet /></main>
      </div>
    </div>
  )
}
