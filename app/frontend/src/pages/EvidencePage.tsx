import { useState } from 'react'
import { ChevronRight } from 'lucide-react'
import clsx from 'clsx'
import { useClaims } from '@/api/client'
import FilterSidebar from '@/components/FilterSidebar'
import PaperDrawer from '@/components/PaperDrawer'
import { DirBadge, Empty, PdfLink, Pager, Spinner } from '@/components/ui'
import { useFilters } from '@/lib/filters'
import { countryLabel, title } from '@/lib/format'
import { PanelLeft } from 'lucide-react'

const LIMIT = 25
export default function EvidencePage() {
  const f = useFilters()
  const offset = Number(f.get('offset')) || 0
  const { data, isLoading } = useClaims(f.api({ limit: LIMIT, offset }))
  const [open, setOpen] = useState<string | null>(null)
  const [paper, setPaper] = useState<string | null>(null)
  const [fo, setFo] = useState(false)
  return (
    <div className="relative flex h-full min-h-0">
      <aside className={clsx('z-20 w-[85%] max-w-xs shrink-0 overflow-auto border-r border-line bg-white shadow-pop lg:static lg:block lg:w-72 lg:shadow-none', 'absolute inset-y-0 left-0', fo ? 'block' : 'hidden')}><FilterSidebar /></aside>
      <section className="min-w-0 grow overflow-auto p-3 sm:p-5">
        <div className="mb-3 flex items-center gap-3">
          <button className="btn-ghost lg:!hidden" onClick={() => setFo(!fo)}><PanelLeft size={15} />Filters{f.active ? ` (${f.active})` : ''}</button>
          <div><h1 className="text-lg font-semibold">Evidence</h1><p className="text-sm text-ink-muted">Every claim with its verbatim quote and the PDF page it came from.</p></div>
        </div>
        <div className="card overflow-hidden">
          {isLoading && <Spinner />}
          {data && data.items.length === 0 && <Empty>No claims match these filters.</Empty>}
          <ul className="divide-y divide-line">
            {data?.items.map((c) => {
              const isOpen = open === c.claim_id
              return (
                <li key={c.claim_id}>
                  <button className="flex w-full items-start gap-2 px-3 py-3 text-left hover:bg-surface-alt sm:px-4" onClick={() => setOpen(isOpen ? null : c.claim_id)} aria-expanded={isOpen}>
                    <ChevronRight size={16} className={clsx('mt-0.5 shrink-0 text-ink-faint transition-transform', isOpen && 'rotate-90')} />
                    <span className="min-w-0 grow">
                      <span className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm font-medium"><span>{c.cause_label}</span><DirBadge d={c.direction} /><span>{c.effect_label}</span></span>
                      {!isOpen && <span className="mt-1 line-clamp-1 block text-xs italic text-ink-muted">“{c.quote}”</span>}
                      <span className="mt-1 block text-xs text-ink-muted">{[c.paper_title, c.year].filter(Boolean).join(' · ')}</span>
                    </span>
                    <span className="hidden shrink-0 flex-col items-end gap-1 sm:flex">{c.study_design && <span className="chip">{title(c.study_design)}</span>}{c.country_iso3 && <span className="chip">{countryLabel(c.country_iso3)}</span>}</span>
                  </button>
                  {isOpen && (
                    <div className="space-y-2 bg-surface-alt px-4 pb-4 pl-9 pt-1">
                      <blockquote className="border-l-2 border-accent-ring pl-3 text-sm italic leading-relaxed text-ink-soft">“{c.quote}”</blockquote>
                      <div className="text-xs text-ink-muted">{[c.venue_name, c.year, c.region_label].filter(Boolean).join(' · ')}</div>
                      <div className="flex flex-wrap items-center gap-3">
                        <PdfLink id={c.paper_id} page={c.page} />
                        <button className="text-xs font-medium text-accent hover:underline" onClick={() => setPaper(c.paper_id)}>Paper details</button>
                        <span className="chip">{c.is_own_finding ? 'Own finding' : 'Cited from other work'}</span>
                      </div>
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
          {data && <Pager total={data.total} limit={LIMIT} offset={offset} onChange={(o) => f.set({ offset: o ? String(o) : null })} />}
        </div>
      </section>
      {paper && <PaperDrawer id={paper} onClose={() => setPaper(null)} />}
    </div>
  )
}
