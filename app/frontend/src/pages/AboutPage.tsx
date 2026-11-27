import { useStats } from '@/api/client'
import { n0 } from '@/lib/format'

const Block = ({ t, children }: { t: string; children: React.ReactNode }) => <section className="card p-5"><h2 className="mb-2 font-semibold">{t}</h2><div className="space-y-2 text-sm leading-relaxed text-ink-soft">{children}</div></section>
export default function AboutPage() {
  const { data: s } = useStats()
  return (
    <div className="h-full overflow-auto p-3 sm:p-5">
      <div className="mx-auto max-w-3xl space-y-4">
        <div><h1 className="text-lg font-semibold">About Smog-KG</h1><p className="text-sm text-ink-muted">How the graph is built, and what it can and cannot tell you.</p></div>
        <Block t="Method">
          <p>We collected open-access, peer-reviewed papers on what drives smog{s ? ` (${n0(s.papers)} papers, ${n0(s.claims)} claims)` : ''}. For every finding we store the cause, the effect, the direction, the study design, and the exact sentence with its PDF page. Claims about the same cause and effect are grouped into one link.</p>
          <p>Each link gets a weight between 0 and 1 from how many independent papers report it as their own finding, the standing of the journals, the strength of the study designs, how well the study region matches South Asia, and whether the papers agree on direction. Links backed by two or more independent papers are rule links; single-source links are candidates, drawn dashed.</p>
          <p>Alongside the literature we hold real data: ground PM2.5 from US embassies and consulates (AirNow), ERA5 weather and CAMS air-quality model output from Open-Meteo, and NASA FIRMS fire detections, for the places listed on the Data page.</p>
        </Block>
        <Block t="Honest limits">
          <ul className="list-disc space-y-1 pl-5">
            <li>Literature links are evidence-weighted, not proven. A high weight means many good papers agree, not that causation is settled.</li>
            <li>Forecasting is the next phase. No forecast numbers are shown anywhere in this platform.</li>
            <li>Most Pakistan-specific papers are paywalled, so they are under-represented. They are queued for library access.</li>
            <li>Claims were extracted by a language model and checked against the verbatim quote. Always use the quote and PDF page to verify a link.</li>
            <li>News counts on the Data page are raw mentions of smog, a weak signal, not a count of events.</li>
          </ul>
        </Block>
        <Block t="Credits">
          <p>Concepts and relations come from credible external ontologies, none of which are ours: ENVO (environment), ChEBI (chemicals), CF Standard Names (climate and forecast variables), RO (relations), ECO (evidence and conclusion), SOSA/SSN (sensor observations) and PROV (provenance).</p>
          <p>Data: OpenAlex (paper metadata), Open-Meteo with ERA5 and CAMS, US State Department AirNow, NASA FIRMS. Air quality classes: US EPA AQI, WHO Air Quality Guidelines 2021 and Pakistan NEQS.</p>
        </Block>
      </div>
    </div>
  )
}
