import { useState } from 'react'
import { Play } from 'lucide-react'
import { sparql } from '@/api/client'
import type { SparqlResult } from '@/api/types'

const P = 'PREFIX skos: <http://www.w3.org/2004/02/skos/core#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n'
const EXAMPLES = [
  { name: 'Concepts by label', q: P + 'SELECT ?concept ?label WHERE {\n  ?concept skos:prefLabel ?label .\n  FILTER(CONTAINS(LCASE(STR(?label)), "burning"))\n} LIMIT 25' },
  { name: 'Graphs and triple counts', q: 'SELECT ?g (COUNT(*) AS ?triples) WHERE {\n  GRAPH ?g { ?s ?p ?o }\n} GROUP BY ?g ORDER BY DESC(?triples) LIMIT 20' },
  { name: 'Most used predicates', q: 'SELECT ?p (COUNT(*) AS ?n) WHERE { ?s ?p ?o }\nGROUP BY ?p ORDER BY DESC(?n) LIMIT 20' },
  { name: 'Is anything stored?', q: 'ASK { ?s ?p ?o }' },
]

function toRows(r: SparqlResult): { vars: string[]; rows: Record<string, string>[] } {
  if (r.results) { const vars = r.head?.vars || Object.keys(r.results.bindings[0] || {}); return { vars, rows: r.results.bindings.map((b) => Object.fromEntries(vars.map((v) => [v, b[v]?.value ?? '']))) } }
  const rows = r.rows || []; return { vars: r.vars || r.head?.vars || Object.keys(rows[0] || {}), rows }
}

export default function QueryPage() {
  const [q, setQ] = useState(EXAMPLES[0].q)
  const [res, setRes] = useState<SparqlResult | null>(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const run = async () => { setBusy(true); setErr(''); try { setRes(await sparql(q)) } catch (e: any) { setErr(String(e.message || e)); setRes(null) } setBusy(false) }
  const t = res && res.boolean === undefined ? toRows(res) : null
  return (
    <div className="h-full overflow-auto p-3 sm:p-5">
      <div className="mx-auto max-w-5xl">
        <h1 className="text-lg font-semibold">Query the graph</h1>
        <p className="mb-3 text-sm text-ink-muted">Read-only SPARQL over the knowledge graph. SELECT and ASK only, 10 second limit, up to 1,000 rows.</p>
        <div className="mb-2 flex flex-wrap gap-2">{EXAMPLES.map((x) => <button key={x.name} className="chip hover:border-accent hover:text-accent" onClick={() => setQ(x.q)}>{x.name}</button>)}</div>
        <div className="card p-3">
          <textarea value={q} onChange={(e) => setQ(e.target.value)} spellCheck={false} rows={9} className="w-full resize-y rounded-lg border border-line-strong bg-surface-alt p-3 font-mono text-[13px] leading-relaxed outline-none focus:border-accent" aria-label="SPARQL query" />
          <div className="mt-2 flex items-center gap-3"><button className="btn-primary" onClick={run} disabled={busy}><Play size={14} />{busy ? 'Running' : 'Run query'}</button>{t && <span className="text-sm text-ink-muted">{t.rows.length} row{t.rows.length === 1 ? '' : 's'}</span>}</div>
        </div>
        {err && <div className="mt-3 rounded-xl border border-line bg-white p-3 text-sm text-ink-soft">The query did not run: {err}</div>}
        {res && res.boolean !== undefined && <div className="card mt-3 p-4 text-sm">Answer: <b>{String(res.boolean)}</b></div>}
        {t && (
          <div className="card mt-3 overflow-auto">
            <table className="w-full text-left text-sm"><thead className="bg-surface-alt text-xs uppercase text-ink-muted"><tr>{t.vars.map((v) => <th key={v} className="px-3 py-2 font-medium">{v}</th>)}</tr></thead>
              <tbody className="divide-y divide-line">{t.rows.map((r, i) => <tr key={i}>{t.vars.map((v) => <td key={v} className="max-w-md break-words px-3 py-1.5 align-top font-mono text-xs">{r[v]}</td>)}</tr>)}</tbody></table>
          </div>
        )}
      </div>
    </div>
  )
}
