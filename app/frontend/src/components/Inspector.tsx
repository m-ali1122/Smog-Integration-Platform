import { X } from 'lucide-react'
import { useEdge } from '@/api/client'
import { catLabel, dirColor, DIR, n2, sgLabel, title, countryLabel } from '@/lib/format'
import { ClaimCard, DirBadge, Section, Spinner } from './ui'

function parseMix(v: unknown): Record<string, number> | null {
  if (!v) return null
  if (typeof v === 'string') { try { return JSON.parse(v) } catch { return null } }
  return v as Record<string, number>
}
function Bar({ v, color = '#b4531f' }: { v?: number | null; color?: string }) {
  return <div className="h-1.5 w-full rounded-full bg-surface-alt"><div className="h-1.5 rounded-full" style={{ width: `${Math.round(Math.max(0, Math.min(1, v || 0)) * 100)}%`, background: color }} /></div>
}
function Row({ k, v, why, bar }: { k: string; v: string; why: string; bar?: number | null }) {
  return (
    <div className="py-1.5">
      <div className="flex items-baseline justify-between text-sm"><span className="font-medium">{k}</span><span className="tabular-nums text-ink-soft">{v}</span></div>
      {bar != null && <Bar v={bar} />}
      <p className="mt-0.5 text-xs leading-snug text-ink-muted">{why}</p>
    </div>
  )
}

export default function Inspector({ edgeId, onClose, onPaper, onFocus }: { edgeId: string; onClose: () => void; onPaper: (id: string) => void; onFocus: (id: string) => void }) {
  const { data, isLoading, error } = useEdge(edgeId)
  const e = data?.edge
  const mix = e ? parseMix((e as any).design_mix ?? (e as any).design_mix_json) : null
  return (
    <div className="flex h-full flex-col bg-white">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <span className="text-sm font-semibold">Causal link</span>
        <button onClick={onClose} aria-label="Close inspector" className="rounded p-1 text-ink-muted hover:bg-surface-alt"><X size={16} /></button>
      </div>
      <div className="min-h-0 grow overflow-auto px-4 pb-8">
        {isLoading && <Spinner />}
        {error && <div className="p-4 text-sm text-ink-muted">This link could not be loaded.</div>}
        {data && e && (
          <>
            <div className="py-3">
              <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-base font-semibold leading-snug">
                <button className="text-left hover:text-accent hover:underline" onClick={() => onFocus(data.cause.concept_id)}>{data.cause.label}</button>
                <DirBadge d={e.direction} />
                <button className="text-left hover:text-accent hover:underline" onClick={() => onFocus(data.effect.concept_id)}>{data.effect.label}</button>
              </div>
              <p className="mt-1.5 text-xs text-ink-muted">{catLabel(data.cause.category)} to {catLabel(data.effect.category)}. Evidence from {e.n_support} independent paper{e.n_support === 1 ? '' : 's'}, {e.n_claims} claim{e.n_claims === 1 ? '' : 's'} in total.{' '}
                {e.tier === 'candidate' ? 'Candidate link: not yet a rule (a rule needs at least 4 independent papers in good journals agreeing on the direction at least 75% of the time).' : 'Rule link: at least 4 independent papers in good journals, agreeing on the direction at least 75% of the time.'}</p>
            </div>
            <Section title="Weight">
              <div className="flex items-end gap-3"><span className="text-3xl font-semibold tabular-nums" style={{ color: dirColor(e.direction) }}>{n2(e.weight)}</span><span className="pb-1 text-xs text-ink-muted">out of 1.00</span></div>
              <Bar v={e.weight} color={dirColor(e.direction)} />
              <p className="mt-2 text-xs leading-snug text-ink-muted">The weight scores how strong the published evidence is. It is evidence-weighted, not proof of causation, and it grows with more independent papers, better venues, stronger study designs and consistent direction.</p>
              <div className="mt-2 divide-y divide-line">
                <Row k="Independent papers" v={String(e.n_support)} bar={Math.min(1, e.n_support / 10)} why="Papers that report this link as their own finding. Claims that only repeat earlier work are not counted twice." />
                <Row k="Papers that disagree" v={String(e.n_contra)} bar={e.n_support ? Math.min(1, (e.n_contra || 0) / e.n_support) : 0} why="Papers reporting the opposite direction. More of these lowers the weight." />
                <Row k="Consistency" v={e.consistency == null ? '-' : n2(e.consistency)} bar={e.consistency} why="How often the papers agree on the direction of the effect." />
                <Row k="Venue score (average)" v={e.mean_venue == null ? '-' : n2(e.mean_venue)} why="Average standing of the journals that published the supporting papers." />
                <Row k="Citation impact (average)" v={e.mean_impact == null ? '-' : n2(e.mean_impact)} why="Average citation strength of the supporting papers." />
                <Row k="Regional match" v={e.region_match == null ? '-' : n2(e.region_match)} bar={e.region_match} why="How closely the study regions match the South Asian setting we apply this to." />
              </div>
              {mix && Object.keys(mix).length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">{Object.entries(mix).map(([k, v]) => <span key={k} className="chip">{title(k)} {v}</span>)}</div>
              )}
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(e.source_groups || []).map((s) => <span key={s} className="chip">{sgLabel(s)}</span>)}
                {(e.countries || []).slice(0, 8).map((s) => <span key={s} className="chip">{countryLabel(s)}</span>)}
              </div>
              <p className="mt-2 text-xs text-ink-faint">Direction: {DIR[e.direction]?.label || e.direction}. {e.year_min && `Published ${e.year_min}${e.year_max && e.year_max !== e.year_min ? `-${e.year_max}` : ''}.`}</p>
            </Section>
            <Section title={`Supporting claims (${data.claims.length})`}>
              <div className="space-y-2.5">{data.claims.map((c) => <ClaimCard key={c.claim_id} c={c} compact onPaper={onPaper} />)}</div>
            </Section>
          </>
        )}
      </div>
    </div>
  )
}
