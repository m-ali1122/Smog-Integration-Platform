import { X } from 'lucide-react'
import { usePaper } from '@/api/client'
import { sgLabel, title } from '@/lib/format'
import { ClaimCard, PdfLink, Section, Spinner } from './ui'

export default function PaperDrawer({ id, onClose }: { id: string; onClose: () => void }) {
  const { data, isLoading } = usePaper(id)
  const p = data?.paper
  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      <div className="absolute inset-0 bg-ink/30" onClick={onClose} />
      <aside className="relative flex h-full w-full max-w-xl flex-col bg-white shadow-pop" role="dialog" aria-label="Paper details">
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <span className="text-sm font-semibold">Paper</span>
          <button onClick={onClose} aria-label="Close" className="rounded p-1 text-ink-muted hover:bg-surface-alt"><X size={16} /></button>
        </div>
        <div className="min-h-0 grow overflow-auto px-4 pb-10">
          {isLoading && <Spinner />}
          {p && data && (
            <>
              <h2 className="mt-4 text-lg font-semibold leading-snug">{p.title}</h2>
              <p className="mt-1 text-sm text-ink-muted">{[p.venue_name, p.year, p.publisher].filter(Boolean).join(' · ')}</p>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                {p.doi && <a className="chip hover:border-accent" href={`https://doi.org/${p.doi.replace(/^https?:\/\/doi.org\//, '')}`} target="_blank" rel="noreferrer">DOI {p.doi.replace(/^https?:\/\/doi.org\//, '')}</a>}
                {p.sjr_best_quartile && <span className="chip">Journal quartile {p.sjr_best_quartile}</span>}
                {p.is_review && <span className="chip">Review</span>}
                {p.cited_by_count != null && <span className="chip">{p.cited_by_count} citations</span>}
                {(p.region_tags || []).map((r) => <span key={r} className="chip">{title(r)}</span>)}
                {(data.pdf_url || p.pdf_relpath) && <PdfLink id={p.paper_id} />}
              </div>
              <Section title={`Datasets used (${data.datasets.length})`} defaultOpen={data.datasets.length > 0 && data.datasets.length < 6}>
                {data.datasets.length === 0 && <p className="text-sm text-ink-muted">No datasets were extracted from this paper.</p>}
                <div className="space-y-2">
                  {data.datasets.map((d) => (
                    <div key={d.dataset_id} className="rounded-xl border border-line p-3 text-sm">
                      <div className="font-medium">{d.name}</div>
                      <div className="mt-0.5 text-xs text-ink-muted">{[d.source_group && sgLabel(d.source_group), d.spatial, d.t_from && `${d.t_from} to ${d.t_to || '?'}`, d.resolution].filter(Boolean).join(' · ')}</div>
                      {d.quote && <p className="mt-1.5 text-xs italic text-ink-soft">“{d.quote}”{d.page ? ` (p. ${d.page})` : ''}</p>}
                    </div>
                  ))}
                </div>
              </Section>
              <Section title={`Claims (${data.claims.length})`}>
                <div className="space-y-2.5">{data.claims.map((c) => <ClaimCard key={c.claim_id} c={{ ...c, paper_title: undefined }} />)}</div>
              </Section>
            </>
          )}
        </div>
      </aside>
    </div>
  )
}
