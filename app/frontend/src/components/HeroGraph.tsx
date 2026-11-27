import { useEffect, useRef } from 'react'
import ForceGraph3D from '3d-force-graph'
import * as THREE from 'three'
import type { GraphData } from '@/api/types'
import { catColor } from '@/lib/format'

/** Pitch hero: slowly rotating low-poly graph inside a drifting haze of particles. Purely decorative (no pointer input). */
export default function HeroGraph({ data }: { data?: GraphData }) {
  const host = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!data || !data.nodes.length || !host.current) return
    const el = host.current
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    const nodes = data.nodes.slice(0, 160).map((n) => ({ ...n }))
    const ids = new Set(nodes.map((n) => n.id))
    const links = data.edges.filter((e) => ids.has(e.source) && ids.has(e.target)).slice(0, 320).map((e) => ({ ...e }))
    const g: any = (ForceGraph3D as any)({ controlType: 'orbit', rendererConfig: { antialias: false, alpha: true, powerPreference: 'low-power' } })(el)
      .width(el.clientWidth).height(el.clientHeight).backgroundColor('rgba(0,0,0,0)').showNavInfo(false)
      .nodeRelSize(3).nodeResolution(6).nodeOpacity(0.9)
      .nodeVal((n: any) => 1 + Math.min(5, Math.sqrt(n.n_papers || 1)))
      .nodeColor((n: any) => catColor(n.category))
      .linkColor(() => '#c7d3e0').linkOpacity(0.28).linkWidth(0).linkResolution(3)
      .enablePointerInteraction(false).cooldownTicks(140)
      .graphData({ nodes, links })
    g.cameraPosition({ z: 330 })
    const ctl = g.controls()
    ctl.enableZoom = false; ctl.enablePan = false; ctl.enableRotate = false
    ctl.autoRotate = !reduce; ctl.autoRotateSpeed = 0.55

    // haze: soft sprite particles
    const c = document.createElement('canvas'); c.width = c.height = 64
    const x = c.getContext('2d')!; const gr = x.createRadialGradient(32, 32, 0, 32, 32, 32)
    gr.addColorStop(0, 'rgba(210,190,170,.55)'); gr.addColorStop(1, 'rgba(210,190,170,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 64)
    const N = 380, pos = new Float32Array(N * 3)
    for (let i = 0; i < N; i++) { pos[i * 3] = (Math.random() - 0.5) * 700; pos[i * 3 + 1] = (Math.random() - 0.5) * 360; pos[i * 3 + 2] = (Math.random() - 0.5) * 500 }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    const mat = new THREE.PointsMaterial({ size: 70, map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, opacity: 0.32, blending: THREE.AdditiveBlending })
    const pts = new THREE.Points(geo, mat); g.scene().add(pts)
    let raf = 0, last = 0
    const loop = (t: number) => {
      raf = requestAnimationFrame(loop)
      if (reduce || t - last < 40) return
      last = t
      const a = geo.attributes.position as THREE.BufferAttribute
      for (let i = 0; i < N; i++) { let px = a.getX(i) + 0.18; if (px > 350) px = -350; a.setX(i, px); a.setY(i, a.getY(i) + Math.sin(t / 3000 + i) * 0.05) }
      a.needsUpdate = true
    }
    raf = requestAnimationFrame(loop)
    const ro = new ResizeObserver(() => g.width(el.clientWidth).height(el.clientHeight)); ro.observe(el)
    const vis = () => { document.hidden ? g.pauseAnimation() : g.resumeAnimation() }
    document.addEventListener('visibilitychange', vis)
    return () => { cancelAnimationFrame(raf); ro.disconnect(); document.removeEventListener('visibilitychange', vis); g._destructor?.(); el.innerHTML = '' }
  }, [data])
  return <div ref={host} className="absolute inset-0" aria-hidden="true" />
}
