import { useState, type ReactNode } from 'react'
import { ChevronDown, ExternalLink } from 'lucide-react'
import clsx from 'clsx'
import type { Claim } from '@/api/types'
import { countryLabel, dirColor, dirLabel, pdfLink, title } from '@/lib/format'

export function Section({ title: t, children, defaultOpen = true, right }: { title: string; children: ReactNode; defaultOpen?: boolean; right?: ReactNode }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="border-b border-line py-3">
      <button className="flex w-full items-center justify-between text-left" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="label">{t}</span>
        <span className="flex items-center gap-2">{right}<ChevronDown size={14} className={clsx('text-ink-faint transition-transform', open && 'rotate-180')} /></span>
      </button>
      {open && <div className="mt-2.5">{children}</div>}
    </div>
  )
}

export function Spinner({ label = 'Loading' }: { label?: string }) {
  return <div className="flex items-center gap-2 p-6 text-sm text-ink-muted"><span className="h-3 w-3 animate-pulse rounded-full bg-accent" />{label}…</div>
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="p-8 text-center text-sm text-ink-muted">{children}</div>
}

export function DirBadge({ d }: { d?: string }) {
  return <span className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium" style={{ background: dirColor(d) + '18', color: dirColor(d) }}><span className="h-1.5 w-1.5 rounded-full" style={{ background: dirColor(d) }} />{dirLabel(d)}</span>
}

export function PdfLink({ id, page, className }: { id: string; page?: number | null; className?: string }) {
  return (
    <a href={pdfLink(id, page)} target="_blank" rel="noreferrer" className={clsx('inline-flex items-center gap-1 text-xs font-medium text-accent hover:underline', className)}>
      <ExternalLink size={12} />{page ? `Open PDF at page ${page}` : 'Open PDF'}
    </a>
  )
}

export function ClaimCard({ c, onPaper, compact }: { c: Claim; onPaper?: (id: string) => void; compact?: boolean }) {
  return (
    <div className="rounded-xl border border-line bg-white p-3.5">
      {!compact && (
        <div className="mb-1.5 flex flex-wrap items-center gap-2 text-sm font-medium">
          <span>{c.cause_label}</span><DirBadge d={c.direction} /><span>{c.effect_label}</span>
        </div>
      )}
      <blockquote className="border-l-2 border-accent-ring pl-3 text-sm italic leading-relaxed text-ink-soft">“{c.quote}”</blockquote>
      <div className="mt-2 text-xs text-ink-muted">
        {c.paper_title && (onPaper ? <button className="text-left font-medium text-ink-soft hover:text-accent hover:underline" onClick={() => onPaper(c.paper_id)}>{c.paper_title}</button> : <span className="font-medium text-ink-soft">{c.paper_title}</span>)}
        <div className="mt-0.5">{[c.venue_name, c.year].filter(Boolean).join(' · ')}</div>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-1.5">
        {c.is_own_finding ? <span className="chip">Own finding</span> : <span className="chip">Cited from other work</span>}
        {c.study_design && <span className="chip">{title(c.study_design)}</span>}
        {c.country_iso3 && <span className="chip">{countryLabel(c.country_iso3)}</span>}
        <span className="grow" />
        <PdfLink id={c.paper_id} page={c.page} />
      </div>
    </div>
  )
}

export function Pager({ total, limit, offset, onChange }: { total: number; limit: number; offset: number; onChange: (o: number) => void }) {
  const page = Math.floor(offset / limit) + 1, pages = Math.max(1, Math.ceil(total / limit))
  return (
    <div className="flex items-center justify-between gap-3 border-t border-line px-3 py-2.5 text-sm text-ink-muted">
      <span>{total ? `${offset + 1}-${Math.min(total, offset + limit)} of ${total.toLocaleString('en-US')}` : 'No results'}</span>
      <span className="flex items-center gap-2">
        <button className="btn-ghost !px-2.5 !py-1" disabled={offset <= 0} onClick={() => onChange(Math.max(0, offset - limit))}>Prev</button>
        <span>Page {page} / {pages}</span>
        <button className="btn-ghost !px-2.5 !py-1" disabled={offset + limit >= total} onClick={() => onChange(offset + limit)}>Next</button>
      </span>
    </div>
  )
}
