import { useEffect, useRef } from 'react'
import ForceGraph from 'force-graph'
import ForceGraph3D from '3d-force-graph'
import type { GraphData } from '@/api/types'
import { catColor, dirColor } from '@/lib/format'

interface Props {
  data: GraphData
  mode: '2d' | '3d'
  selectedEdge?: string | null
  focusNode?: string | null
  onNode?: (id: string) => void
  onEdge?: (id: string) => void
  onBackground?: () => void
}
const copy = (d: GraphData) => ({
  nodes: d.nodes.map((n) => ({ ...n })),
  links: d.edges.map((e) => ({ ...e })),
})
const reduced = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** weak pull to the centre so disconnected islands stay near the main cluster */
function gravity(k: number) {
  let nodes: any[] = []
  const f: any = (alpha: number) => { for (const n of nodes) { n.vx -= (n.x || 0) * k * alpha; n.vy -= (n.y || 0) * k * alpha; if (n.z !== undefined) n.vz -= (n.z || 0) * k * alpha } }
  f.initialize = (n: any[]) => { nodes = n }
  return f
}
function fit(inst: any) {
  const ns: any[] = inst.graphData().nodes
  if (!ns.length) return
  const mx = ns.reduce((a, n) => a + (n.x || 0), 0) / ns.length, my = ns.reduce((a, n) => a + (n.y || 0), 0) / ns.length
  const sd = Math.sqrt(ns.reduce((a, n) => a + (n.x - mx) ** 2 + (n.y - my) ** 2, 0) / ns.length) || 1
  inst.zoomToFit?.(400, 50, (n: any) => Math.hypot(n.x - mx, n.y - my) < 2.6 * sd)
}
export default function GraphCanvas({ data, mode, selectedEdge, focusNode, onNode, onEdge, onBackground }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const g = useRef<any>(null)
  const cb = useRef({ onNode, onEdge, onBackground, selectedEdge, focusNode })
  cb.current = { onNode, onEdge, onBackground, selectedEdge, focusNode }

  // (re)create the engine when the mode changes
  useEffect(() => {
    const el = host.current!
    el.innerHTML = ''
    const w = el.clientWidth || 600, h = el.clientHeight || 500
    let inst: any
    if (mode === '2d') {
      inst = (ForceGraph as any)()(el)
        .width(w).height(h).backgroundColor('#fbfcfd')
        .nodeId('id').nodeRelSize(4)
        .nodeVal((n: any) => 1 + Math.min(6, Math.sqrt(n.n_papers || 1)))
        .nodeColor((n: any) => catColor(n.category))
        .linkColor((l: any) => (l.id === cb.current.selectedEdge ? '#14202e' : dirColor(l.direction) + (l.tier === 'candidate' ? '99' : 'cc')))
        .linkWidth((l: any) => (l.id === cb.current.selectedEdge ? 1.5 : 0) + 0.6 + 3.2 * (l.weight || 0))
        .linkLineDash((l: any) => (l.tier === 'candidate' ? [3, 2] : null))
        .linkDirectionalArrowLength(4).linkDirectionalArrowRelPos(0.92)
        .linkHoverPrecision(7)
        .nodeCanvasObject((n: any, ctx: CanvasRenderingContext2D, scale: number) => {
          const r = 4 * Math.sqrt(1 + Math.min(6, Math.sqrt(n.n_papers || 1)))
          ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, 2 * Math.PI); ctx.fillStyle = catColor(n.category); ctx.fill()
          if (n.id === cb.current.focusNode) { ctx.lineWidth = 2 / scale; ctx.strokeStyle = '#14202e'; ctx.stroke() }
          const important = (n.n_papers || 0) >= 6 || n.id === cb.current.focusNode
          if (scale > 1.6 || (important && scale > 0.6) || (scale > 1.1 && (n.n_papers || 0) >= 2)) {
            const fs = Math.max(10 / scale, 3)
            ctx.font = `${fs}px Inter, system-ui, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'top'
            const t = n.label.length > 34 ? n.label.slice(0, 32) + '…' : n.label
            ctx.lineWidth = 3 / scale; ctx.strokeStyle = 'rgba(251,252,253,.92)'; ctx.strokeText(t, n.x, n.y + r + 1.5)
            ctx.fillStyle = '#243247'; ctx.fillText(t, n.x, n.y + r + 1.5)
          }
        })
        .nodePointerAreaPaint((n: any, color: string, ctx: CanvasRenderingContext2D) => { ctx.fillStyle = color; ctx.beginPath(); ctx.arc(n.x, n.y, 9, 0, 2 * Math.PI); ctx.fill() })
        .nodeLabel((n: any) => `${n.label} (${n.n_papers} papers)`)
        .linkLabel((l: any) => `${l.source.label} → ${l.target.label}`)
        .d3VelocityDecay(0.35).cooldownTicks(160)
      inst.d3Force('charge')?.strength(-260)
      inst.d3Force('link')?.distance(70)
      inst.d3Force('gravity', gravity(0.06))
      inst.onEngineStop(() => fit(inst))
    } else {
      inst = (ForceGraph3D as any)({ controlType: 'orbit' })(el)
        .width(w).height(h).backgroundColor('#fbfcfd').showNavInfo(false)
        .nodeId('id').nodeRelSize(3).nodeResolution(8)
        .nodeVal((n: any) => 1 + Math.min(6, Math.sqrt(n.n_papers || 1)))
        .nodeColor((n: any) => catColor(n.category))
        .nodeOpacity(0.95)
        .linkColor((l: any) => dirColor(l.direction))
        .linkOpacity(0.55)
        .linkWidth((l: any) => (l.id === cb.current.selectedEdge ? 2.5 : 0.3 + 1.6 * (l.weight || 0)))
        .linkResolution(4)
        .linkDirectionalArrowLength(3.5).linkDirectionalArrowRelPos(1)
        .nodeLabel((n: any) => `${n.label} (${n.n_papers} papers)`)
        .linkLabel((l: any) => `${l.source.label} → ${l.target.label}`)
        .cooldownTicks(120)
      inst.d3Force('gravity', gravity(0.05))
    }
    inst.onNodeClick((n: any) => cb.current.onNode?.(n.id))
    inst.onLinkClick((l: any) => cb.current.onEdge?.(l.id))
    inst.onBackgroundClick(() => cb.current.onBackground?.())
    inst.graphData(copy(g.current?.__data ?? { nodes: [], edges: [] }))
    g.current = inst
    if (mode === '3d' && !reduced()) inst.controls().autoRotate = false
    const ro = new ResizeObserver(() => { inst.width(el.clientWidth).height(el.clientHeight) })
    ro.observe(el)
    return () => { ro.disconnect(); inst._destructor?.(); el.innerHTML = ''; g.current = null }
  }, [mode])

  // feed data
  useEffect(() => {
    const inst = g.current; if (!inst) return
    inst.__data = data
    inst.graphData(copy(data))
    if (mode === '2d') setTimeout(() => fit(inst), 700)
  }, [data, mode])

  // restyle on selection change
  useEffect(() => { const i = g.current; if (!i) return; i.linkColor(i.linkColor()); i.linkWidth(i.linkWidth()); i.nodeColor?.(i.nodeColor()) }, [selectedEdge, focusNode])

  return <div ref={host} className="absolute inset-0" />
}
