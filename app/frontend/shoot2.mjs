import { chromium } from 'playwright-core'
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] })
for (const [n,w,h] of [['1440',1440,900],['390',390,844]]) {
const p = await (await b.newContext({ viewport: { width: w, height: h } })).newPage()
p.on('pageerror', (e) => console.log('ERR', e.message))
await p.goto('http://127.0.0.1:5173/app/graph?edge=e-386569a9054c&focus=pm2-5', { waitUntil: 'load' })
await p.waitForTimeout(3500)
await p.screenshot({ path: `screenshots/graph-edge-${n}.png` })
}
await b.close()
