import { chromium } from 'playwright-core'
const base = process.argv[2] || 'http://127.0.0.1:5173'
const pages = [['pitch', '/'], ['graph', '/app/graph'], ['graph3d', '/app/graph?view=3d'], ['evidence', '/app/evidence'], ['papers', '/app/papers'], ['data', '/app/data'], ['query', '/app/query'], ['about', '/app/about']]
const only = process.argv[3]
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
for (const [name, w, h] of [['1440', 1440, 900], ['390', 390, 844]]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h } })
  for (const [n, path] of pages) {
    if (only && n !== only) continue
    const p = await ctx.newPage()
    p.on('pageerror', (e) => console.log(n, name, 'PAGEERR', e.message))
    p.on('console', (m) => { if (m.type() === 'error') console.log(n, name, 'CONSOLE', m.text().slice(0, 200)) })
    await p.goto(base + path, { waitUntil: 'load' })
    await p.waitForTimeout(n.startsWith('graph') || n === 'pitch' ? 4500 : 1800)
    if (n === 'pitch') { await p.screenshot({ path: `screenshots/${n}-${name}-hero.png` }); await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 500) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 120)) } window.scrollTo(0, 0) }); await p.waitForTimeout(800) }
    await p.screenshot({ path: `screenshots/${n}-${name}.png`, fullPage: n === 'pitch' })
    await p.close()
  }
  await ctx.close()
}
await b.close()
