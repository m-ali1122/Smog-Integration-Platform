import { useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { usePapers } from '@/api/client'
import PaperDrawer from '@/components/PaperDrawer'
import { Empty, Pager, Spinner } from '@/components/ui'
import { useFilters } from '@/lib/filters'

const LIMIT = 25
export default function PapersPage() {
  const f = useFilters()
  const offset = Number(f.get('offset')) || 0
  const [q, setQ] = useState(f.get('q'))
  useEffect(() => { const t = setTimeout(() => { if (q !== f.get('q')) f.set({ q: q || null }) }, 350); return () => clearTimeout(t) }, [q]) // eslint-disable-line
  const { data, isLoading } = usePapers(f.api({ limit: LIMIT, offset }))
  const [paper, setPaper] = useState<string | null>(f.get('paper') || null)
  return (
    <div className="h-full overflow-auto p-3 sm:p-5">
      <div className="mx-auto max-w-5xl">
        <h1 className="text-lg font-semibold">Paper library</h1>
        <p className="mb-3 text-sm text-ink-muted">The peer-reviewed papers behind every link. Open one to see its claims and the datasets it used.</p>
        <div className="relative mb-3 max-w-md"><Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint" /><input className="input !pl-8" placeholder="Search titles" value={q} onChange={(e) => setQ(e.target.value)} /></div>
        <div className="card overflow-hidden">
          {isLoading && <Spinner />}
          {data && data.items.length === 0 && <Empty>No papers match.</Empty>}
          <ul className="divide-y divide-line">
            {data?.items.map((p) => (
              <li key={p.paper_id}>
                <button className="flex w-full items-start gap-3 px-4 py-3 text-left hover:bg-surface-alt" onClick={() => setPaper(p.paper_id)}>
                  <span className="min-w-0 grow">
                    <span className="block text-sm font-medium leading-snug">{p.title}</span>
                    <span className="mt-0.5 block text-xs text-ink-muted">{[p.venue_name, p.year].filter(Boolean).join(' · ')}</span>
                  </span>
                  <span className="flex shrink-0 flex-col items-end gap-1 text-xs"><span className="chip">{p.n_claims} claims</span>{p.n_datasets > 0 && <span className="chip">{p.n_datasets} datasets</span>}</span>
                </button>
              </li>
            ))}
          </ul>
          {data && <Pager total={data.total} limit={LIMIT} offset={offset} onChange={(o) => f.set({ offset: o ? String(o) : null })} />}
        </div>
      </div>
      {paper && <PaperDrawer id={paper} onClose={() => setPaper(null)} />}
    </div>
  )
}
