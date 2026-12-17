// Genera la locución neural y sus tiempos de subtítulos a partir de los guiones por pantalla.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
import { CHAPTERS } from './chapters.mjs'

const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const outputDir = path.join(frontendDir, 'artifacts', 'manual-usuario', 'v2', 'voz')
fs.mkdirSync(outputDir, { recursive: true })

const requested = new Set(process.argv.slice(2))
const chapters = requested.size ? CHAPTERS.filter(chapter => requested.has(chapter.id)) : CHAPTERS
if (!chapters.length) throw new Error('No se reconocieron identificadores de pantalla.')

for (const chapter of chapters) {
  const textPath = path.join(outputDir, chapter.id + '.txt')
  const audioPath = path.join(outputDir, chapter.id + '.mp3')
  const subtitlePath = path.join(outputDir, chapter.id + '.srt')
  fs.writeFileSync(textPath, chapter.cues.map(cue => cue.text).join('\n'), 'utf8')
  const result = spawnSync('uvx', [
    'edge-tts',
    '--voice=es-PE-CamilaNeural',
    '--rate=-8%',
    '--file=' + textPath,
    '--write-media=' + audioPath,
    '--write-subtitles=' + subtitlePath,
    '--no-progress'
  ], { cwd: frontendDir, encoding: 'utf8', maxBuffer: 8 * 1024 * 1024, shell: process.platform === 'win32' })
  if (result.status !== 0 || !fs.existsSync(audioPath) || !fs.existsSync(subtitlePath)) {
    throw new Error('Falló la locución de ' + chapter.id + ': ' + (result.stderr || result.stdout || result.error))
  }
  console.log(chapter.id + ': locución y subtítulos generados.')
}
