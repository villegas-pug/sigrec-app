// Ensambla WebM, locución neural y subtítulos WebVTT; publica cada pantalla como MP4 1080p independiente.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
import { CHAPTERS } from './chapters.mjs'
import { manualArtifactsDir, mediaTool } from '../manual-tools.mjs'

const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const root = path.join(manualArtifactsDir, 'v2')
const rawDir = path.join(root, 'registro')
const voiceDir = path.join(root, 'voz')
const outputDir = path.join(frontendDir, 'public', 'manual', 'v2')
const ffmpeg = mediaTool('ffmpeg')
const ffprobe = mediaTool('ffprobe')
fs.mkdirSync(outputDir, { recursive: true })

function run(executable, args) {
  const result = spawnSync(executable, args, { cwd: frontendDir, encoding: 'utf8', maxBuffer: 12 * 1024 * 1024 })
  if (result.status !== 0) throw new Error(result.stderr || result.stdout || String(result.error))
  return result.stdout || ''
}

function parseSrt(file) {
  const blocks = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '').trim().split(/\r?\n\s*\r?\n/)
  return blocks.map(block => {
    const lines = block.split(/\r?\n/)
    const index = lines.findIndex(line => line.includes('-->'))
    if (index < 0) return null
    const match = lines[index].match(/(\d{2}:\d{2}:\d{2}[,.]\d{3})\s+-->\s+(\d{2}:\d{2}:\d{2}[,.]\d{3})/)
    return match ? { start: match[1].replace(',', '.'), end: match[2].replace(',', '.') } : null
  }).filter(Boolean)
}

function seconds(stamp) {
  const parts = stamp.replace(',', '.').split(':')
  return Number(parts[0]) * 3600 + Number(parts[1]) * 60 + Number(parts[2])
}

function vttFor(chapter, index) {
  const cues = parseSrt(path.join(voiceDir, chapter.id + '.srt'))
  if (cues.length !== chapter.cues.length) throw new Error(chapter.id + ': cantidad de subtítulos inesperada.')
  let output = 'WEBVTT\n\n'
  cues.forEach((cue, cueIndex) => {
    const next = cues[cueIndex + 1]
    const end = next && seconds(next.start) < seconds(cue.end) ? next.start : cue.end
    output += cue.start + ' --> ' + end + '\n'
    output += String(index + 1).padStart(2, '0') + ' · ' + chapter.title + '\n'
    output += chapter.cues[cueIndex].text + '\n\n'
  })
  return output
}

function probe(file) {
  return JSON.parse(run(ffprobe, ['-v', 'error', '-show_entries', 'format=duration,size:stream=codec_type,codec_name,width,height', '-of', 'json', file]))
}

const manifestPath = path.join(rawDir, 'manifest.json')
if (!fs.existsSync(manifestPath)) throw new Error('Falta la manifestación de las grabaciones.')
const recorded = JSON.parse(fs.readFileSync(manifestPath, 'utf8'))
if (recorded.length !== CHAPTERS.length) throw new Error('Se requieren las diez grabaciones antes del ensamblado final.')
const recordedById = new Map(recorded.map(item => [item.id, item]))
if (CHAPTERS.some(chapter => !recordedById.has(chapter.id))) throw new Error('Falta una pantalla en la grabación.')

const catalog = []
const routeNames = {
  start: 'inicio', centers: 'centros', incidents: 'incidencias', budget: 'necesidades',
  inventory: 'inventario', services: 'servicios', vehicles: 'vehiculos',
  itineraries: 'itinerarios', fuel: 'combustible'
}
const demonstrations = [
  '# Demostraciones del manual audiovisual v2', '',
  'Una fila por explicación de cada pantalla. Los instantes se miden en el audio neural y se conservan en los MP4 finales.', '',
  '| Capítulo | Instante | Explicación |', '| --- | --- | --- |'
]
const audit = []

for (let index = 0; index < CHAPTERS.length; index++) {
  const chapter = CHAPTERS[index]
  const recording = recordedById.get(chapter.id)
  if (recording.failures?.length) throw new Error(chapter.id + ': hay acciones que no se pudieron grabar: ' + recording.failures.join(' / '))
  const videoIn = path.join(rawDir, chapter.id + '.webm')
  const audioIn = path.join(voiceDir, chapter.id + '.mp3')
  const tempMp4 = path.join(rawDir, chapter.id + '-encoded.mp4')
  const vttPath = path.join(outputDir, chapter.id + '.vtt')
  const badgePath = path.join(rawDir, chapter.id + '-title.txt')
  const finalMp4 = path.join(outputDir, chapter.id + '.mp4')
  const title = String(index + 1).padStart(2, '0') + ' · ' + chapter.title

  fs.writeFileSync(badgePath, title, 'utf8')
  fs.writeFileSync(vttPath, vttFor(chapter, index), 'utf8')
  const filter = 'scale=1834:1032:flags=lanczos,pad=1920:1080:43:48:color=0x082f49,' +
    'drawtext=fontfile=\'C\\:/Windows/Fonts/arial.ttf\':textfile=\'artifacts/manual-usuario/v2/registro/' +
    chapter.id + '-title.txt\':fontsize=22:fontcolor=white:x=20:y=12'
  run(ffmpeg, [
    '-hide_banner', '-loglevel', 'error', '-y',
    '-i', videoIn, '-i', audioIn,
    '-vf', filter, '-r', '25', '-c:v', 'libx264', '-threads', '2',
    '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', tempMp4
  ])
  run(ffmpeg, [
    '-hide_banner', '-loglevel', 'error', '-y',
    '-i', tempMp4, '-i', vttPath,
    '-map', '0:v:0', '-map', '0:a:0', '-map', '1:0',
    '-c:v', 'copy', '-c:a', 'copy', '-c:s', 'mov_text',
    '-metadata:s:s:0', 'language=spa', '-disposition:s:0', 'default',
    '-movflags', '+faststart', finalMp4
  ])
  const info = probe(finalMp4)
  const video = info.streams.find(stream => stream.codec_type === 'video')
  const audio = info.streams.find(stream => stream.codec_type === 'audio')
  const subtitles = info.streams.filter(stream => stream.codec_type === 'subtitle')
  const bytes = fs.statSync(finalMp4).size
  if (!video || video.width < 1920 || video.height < 1080) throw new Error(chapter.id + ': resolución inferior a Full HD.')
  if (!audio || !subtitles.some(stream => stream.codec_name === 'mov_text')) throw new Error(chapter.id + ': falta audio o subtítulos internos.')
  if (bytes >= 100 * 1024 * 1024) throw new Error(chapter.id + ': MP4 supera 100 MiB.')
  const posterSeconds = Math.min(5, Number(info.format.duration) / 2)
  run(ffmpeg, ['-hide_banner', '-loglevel', 'error', '-y', '-ss', String(posterSeconds), '-i', finalMp4, '-frames:v', '1', '-update', '1', path.join(outputDir, chapter.id + '.jpg')])
  const topics = chapter.topics
  catalog.push({
    id: chapter.id, title: chapter.title, routes: routeNames[chapter.id] ? [routeNames[chapter.id]] : [],
    topics, duration: Number(info.format.duration),
    video: 'manual/v2/' + chapter.id + '.mp4',
    subtitles: 'manual/v2/' + chapter.id + '.vtt',
    poster: 'manual/v2/' + chapter.id + '.jpg'
  })
  const cueTimes = recording.cueTimes
  chapter.cues.forEach((cue, cueIndex) => {
    demonstrations.push('| ' + String(index + 1).padStart(2, '0') + ' · ' + chapter.title + ' | ' +
      cueTimes[cueIndex].start.toFixed(3) + ' s | ' + cue.text.replaceAll('|', ' / ') + ' |')
  })
  audit.push({ id: chapter.id, duration: Number(info.format.duration), bytes, width: video.width, height: video.height, audio: audio.codec_name, subtitles: subtitles.length })
  console.log(chapter.id + ': ' + Number(info.format.duration).toFixed(1) + ' s, ' + (bytes / 1024 / 1024).toFixed(1) + ' MiB.')
  if (fs.existsSync(tempMp4)) fs.unlinkSync(tempMp4)
}

const config = '// Catálogo generado desde los medios finales; duraciones medidas con ffprobe.\n' +
  'export const MANUAL_CHAPTERS = ' + JSON.stringify(catalog, null, 2) + '\n\n' +
  'export const MANUAL_CHAPTER_ALIASES = Object.freeze(' + JSON.stringify({
    assets: 'centers', infrastructure: 'centers', profiles: 'inventory',
    common: 'centers', mobile: 'manual'
  }, null, 2) + ')\n'
fs.writeFileSync(path.join(frontendDir, 'src', 'config', 'manual.js'), config, 'utf8')
fs.writeFileSync(path.join(frontendDir, 'docs', 'manual-demonstrations.md'), demonstrations.join('\n') + '\n', 'utf8')
fs.writeFileSync(path.join(rawDir, 'audit.json'), JSON.stringify(audit, null, 2), 'utf8')
