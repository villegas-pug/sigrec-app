// Graba una toma por pantalla con Playwright CLI y sincroniza sus acciones con los tiempos de voz.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
import { CHAPTERS } from './chapters.mjs'
import { mediaTool } from '../manual-tools.mjs'

const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const artifactDir = path.join(frontendDir, 'artifacts', 'manual-usuario', 'v2')
const voiceDir = path.join(artifactDir, 'voz')
const rawDir = path.join(artifactDir, 'registro')
const ffprobe = mediaTool('ffprobe')
fs.mkdirSync(rawDir, { recursive: true })

function run(executable, args, options = {}) {
  const result = spawnSync(executable, args, {
    cwd: frontendDir, encoding: 'utf8', maxBuffer: 24 * 1024 * 1024,
    shell: process.platform === 'win32', ...options
  })
  if (result.status !== 0) throw new Error(result.stderr || result.stdout || String(result.error))
  return result.stdout || ''
}

function cli(args) {
  const command = process.platform === 'win32' ? 'playwright-cli.cmd' : 'playwright-cli'
  return run(command, ['-s=manual-v2', ...args])
}

function secondsFromSrt(stamp) {
  const parts = stamp.replace(',', '.').split(':')
  return Number(parts[0]) * 3600 + Number(parts[1]) * 60 + Number(parts[2])
}

function readSubtitleTimes(chapter) {
  const file = path.join(voiceDir, chapter.id + '.srt')
  const blocks = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '').trim().split(/\r?\n\s*\r?\n/)
  const cues = blocks.map(block => {
    const lines = block.split(/\r?\n/)
    const match = lines.find(line => line.includes('-->'))
    if (!match) return null
    const times = match.match(/(\d{2}:\d{2}:\d{2}[,.]\d{3})\s+-->\s+(\d{2}:\d{2}:\d{2}[,.]\d{3})/)
    return times ? { start: secondsFromSrt(times[1]), end: secondsFromSrt(times[2]) } : null
  }).filter(Boolean)
  if (cues.length !== chapter.cues.length) {
    throw new Error(chapter.id + ': el sintetizador produjo ' + cues.length + ' subtítulos para ' + chapter.cues.length + ' frases.')
  }
  return cues
}

function buildCaptureCode(chapter, cueTimes, audioDuration, recordingPath) {
  const tasks = chapter.cues.map((cue, index) => cue.action
    ? 'tasks.push({ at: ' + JSON.stringify(cueTimes[index].start) + ', run: ' + cue.action.toString() + ' });'
    : '').filter(Boolean).join('\n')
  const source = [
    'async page => {',
    '  page.setDefaultTimeout(3500);',
    '  await page.setViewportSize({ width: 1920, height: 1080 });',
    '  await page.goto(' + JSON.stringify('http://10.101.0.36:9000/sigrec/#/' + chapter.route) + ', { waitUntil: "domcontentloaded" });',
    '  await page.evaluate(() => { document.querySelectorAll("#manual-mobile-preview, #manual-mobile-preview-shell").forEach(el => el.remove()); const app = document.querySelector("#q-app"); if (app) app.removeAttribute("style"); document.body.style.removeProperty("background"); document.body.style.removeProperty("overflow"); });',
    '  await page.waitForTimeout(1100);',
    '  await page.keyboard.press("Escape").catch(() => {});',
    '  await page.evaluate(() => window.scrollTo(0, 0));',
    '  await page.waitForTimeout(250);',
    '  await page.addStyleTag({ content: "header a[aria-label=\\\"Ir al inicio\\\"] img{display:none!important} header a[aria-label=\\\"Ir al inicio\\\"]:after{content:\\\"INABIF\\\";font:700 16px Arial,sans-serif;color:#114e83}" });',
    '  await page.screencast.start({ path: ' + JSON.stringify(recordingPath) + ', size: { width: 1920, height: 1080 } });',
    '  const started = Date.now();',
    '  let active = false;',
    '  const failures = [];',
    '  const clearFocus = async () => { if (active) { await page.evaluate(() => document.getElementById("sigrec-manual-focus")?.remove()).catch(() => {}); active = false; } };',
    '  const focus = async (locator, label) => {',
    '    await clearFocus();',
    '    await locator.scrollIntoViewIfNeeded({ timeout: 2000 }).catch(() => {});',
    '    let box = await locator.boundingBox();',
    '    if (!box) throw new Error("No se encontró el control: " + label);',
    '    if (box.width > 720) { const textBox = await locator.evaluate(el => { const range = document.createRange(); range.selectNodeContents(el); const r = range.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; }).catch(() => null); if (textBox?.width > 0 && textBox.width <= 720) box = textBox; }',
    '    const x = Math.round(box.x), y = Math.round(box.y), w = Math.max(36, Math.round(box.width)), h = Math.max(28, Math.round(box.height));',
    '    active = true;',
    '    await page.evaluate(({x,y,w,h,label}) => {',
    '      const root = document.createElement("div"); root.id = "sigrec-manual-focus";',
    '      Object.assign(root.style, { position: "fixed", inset: "0", pointerEvents: "none", zIndex: "2147483647" });',
    '      const frame = document.createElement("div");',
    '      Object.assign(frame.style, { position: "fixed", left: x+"px", top: y+"px", width: w+"px", height: h+"px", border: "3px solid #f2a900", borderRadius: "7px", boxShadow: "0 0 0 1200px rgba(10,25,40,.12)", boxSizing: "border-box", pointerEvents: "none" });',
    '      const badge = document.createElement("div"); badge.textContent = label;',
    '      Object.assign(badge.style, { position: "fixed", left: x+"px", top: Math.max(4,y-39)+"px", padding: "7px 11px", background: "#082f49", color: "white", borderRadius: "6px", font: "600 16px Arial,sans-serif", boxShadow: "0 2px 8px #0005", pointerEvents: "none" });',
    '      root.append(frame,badge); document.documentElement.appendChild(root);',
    '    }, { x, y, w, h, label });',
    '  };',
    '  const ui = {',
    '    focus, clearFocus,',
    '    click: async (locator,label) => { await focus(locator,label); await page.waitForTimeout(350); await clearFocus(); await locator.click({ timeout: 3000 }); await page.waitForTimeout(320); },',
    '    fill: async (locator,value,label) => { await focus(locator,label); await locator.fill(value,{ timeout: 3000 }); await page.waitForTimeout(420); },',
    '    scrollTo: async locator => { await clearFocus(); await locator.scrollIntoViewIfNeeded({ timeout: 2500 }); await page.waitForTimeout(450); }',
    '  };',
    '  const tasks = [];',
    tasks,
    '  for (const task of tasks) {',
    '    const delay = started + task.at * 1000 - Date.now();',
    '    if (delay > 0) await page.waitForTimeout(delay);',
    '    try { await clearFocus(); await task.run(page, ui); } catch (error) { failures.push(String(error)); await clearFocus(); }',
    '  }',
    '  await clearFocus();',
    '  const remaining = started + (' + JSON.stringify(audioDuration + 1.4) + ') * 1000 - Date.now();',
    '  if (remaining > 0) await page.waitForTimeout(remaining);',
    '  const elapsed = (Date.now() - started) / 1000;',
    '  await page.screencast.stop();',
    '  return { id: ' + JSON.stringify(chapter.id) + ', duration: elapsed, failures, url: page.url() };',
    '}'
  ]
  return source.join('\n')
}

const requested = new Set(process.argv.slice(2))
const chapters = requested.size ? CHAPTERS.filter(chapter => requested.has(chapter.id)) : CHAPTERS
if (!chapters.length) throw new Error('No se reconocieron identificadores de pantalla.')

const manifestPath = path.join(rawDir, 'manifest.json')
let manifest = requested.size && fs.existsSync(manifestPath)
  ? JSON.parse(fs.readFileSync(manifestPath, 'utf8'))
  : []
for (const chapter of chapters) {
  const voicePath = path.join(voiceDir, chapter.id + '.mp3')
  const info = JSON.parse(run(ffprobe, ['-v', 'error', '-show_entries', 'format=duration', '-of', 'json', voicePath]))
  const audioDuration = Number(info.format.duration)
  const cueTimes = readSubtitleTimes(chapter)
  const output = path.join(rawDir, chapter.id + '.webm')
  const scriptPath = path.join(rawDir, chapter.id + '-capture.js')
  fs.writeFileSync(scriptPath, buildCaptureCode(chapter, cueTimes, audioDuration, output), 'utf8')
  const log = cli(['run-code', '--filename=' + path.relative(frontendDir, scriptPath)])
  fs.writeFileSync(path.join(rawDir, chapter.id + '-capture.log'), log, 'utf8')
  const line = log.split(/\r?\n/).find(value => value.startsWith('{"id":'))
  if (!line) throw new Error(chapter.id + ': la captura no devolvió un estado.')
  const result = JSON.parse(line)
  manifest = manifest.filter(item => item.id !== chapter.id)
  manifest.push({ id: chapter.id, title: chapter.title, route: chapter.route, topics: chapter.topics, cues: chapter.cues.map(cue => cue.text), cueTimes, audioDuration, duration: result.duration, failures: result.failures })
  manifest.sort((a, b) => CHAPTERS.findIndex(ch => ch.id === a.id) - CHAPTERS.findIndex(ch => ch.id === b.id))
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2))
  console.log(chapter.id + ': ' + result.duration.toFixed(1) + ' s; ' + result.failures.length + ' observaciones.')
}
