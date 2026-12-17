// Concatena el manual v2 en un maestro local con subtítulos y capítulos continuos.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
import { MANUAL_CHAPTERS } from '../../src/config/manual.js'
import { manualArtifactsDir, mediaTool } from '../manual-tools.mjs'

const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const artifactRoot = path.join(manualArtifactsDir, 'v2')
const recordingDir = path.join(artifactRoot, 'registro')
const outputDir = path.join(artifactRoot, 'maestro')
const outputVideo = path.join(outputDir, 'SIGREC-manual-consolidado-v2-1080p.mp4')
const outputVtt = path.join(outputDir, 'SIGREC-manual-consolidado-v2-1080p.vtt')
const concatFile = path.join(outputDir, 'fuentes.ffconcat')
const metadataFile = path.join(outputDir, 'capitulos.ffmetadata')
const ffmpeg = mediaTool('ffmpeg')
const ffprobe = mediaTool('ffprobe')
const pauseMs = 400
const maxBytes = 100 * 1024 * 1024

fs.mkdirSync(outputDir, { recursive: true })

function run(executable, args) {
  const result = spawnSync(executable, args, { cwd: frontendDir, encoding: 'utf8', maxBuffer: 12 * 1024 * 1024 })
  if (result.status !== 0) throw new Error(result.stderr || result.stdout || String(result.error))
  return result.stdout || ''
}

function stampMs(value) {
  const normalized = value.replace(',', '.')
  const [clock, fraction = '0'] = normalized.split('.')
  const parts = clock.split(':').map(Number)
  const seconds = parts.length === 3
    ? parts[0] * 3600 + parts[1] * 60 + parts[2]
    : parts[0] * 60 + parts[1]
  return Math.round(seconds * 1000 + Number(('0.' + fraction).slice(0, 5)) * 1000)
}

function formatVtt(ms) {
  const wholeSeconds = Math.floor(ms / 1000)
  const hours = Math.floor(wholeSeconds / 3600)
  const minutes = Math.floor((wholeSeconds % 3600) / 60)
  const seconds = wholeSeconds % 60
  const milliseconds = ms % 1000
  return [hours, minutes, seconds].map(value => String(value).padStart(2, '0')).join(':') + '.' + String(milliseconds).padStart(3, '0')
}

function formatFfmpegTime(ms) {
  return formatVtt(ms)
}

function parseVtt(file) {
  const text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '')
  if (!text.startsWith('WEBVTT')) throw new Error(path.basename(file) + ': cabecera WebVTT inválida.')
  return text.split(/\r?\n\s*\r?\n/).slice(1).map(block => {
    const lines = block.split(/\r?\n/)
    const timingIndex = lines.findIndex(line => line.includes('-->'))
    if (timingIndex < 0) return null
    const match = lines[timingIndex].match(/(\d{2}:\d{2}:\d{2}[,.]\d{3}|\d{2}:\d{2}[,.]\d{3})\s+-->\s+(\d{2}:\d{2}:\d{2}[,.]\d{3}|\d{2}:\d{2}[,.]\d{3})(.*)/)
    if (!match) throw new Error(path.basename(file) + ': tiempo de subtítulo inválido.')
    return {
      start: stampMs(match[1]),
      end: stampMs(match[2]),
      settings: match[3] || '',
      text: lines.slice(timingIndex + 1).join('\n')
    }
  }).filter(Boolean)
}

function concatPath(file) {
  const normalized = file.replaceAll('\\', '/')
  return "'" + normalized.replaceAll("'", "'\\''") + "'"
}

function escapeMetadata(value) {
  return value.replaceAll('\\', '\\\\').replaceAll('=', '\\=').replaceAll(';', '\\;').replaceAll('#', '\\#')
}

function probe(file) {
  return JSON.parse(run(ffprobe, [
    '-v', 'error', '-show_chapters',
    '-show_entries', 'format=duration,size:stream=codec_type,codec_name,width,height,sample_rate,channels:chapter=start_time,end_time:chapter_tags=title',
    '-of', 'json', file
  ]))
}

const manifestPath = path.join(recordingDir, 'manifest.json')
if (!fs.existsSync(manifestPath)) throw new Error('Falta la manifestación de grabación v2.')
const recordings = JSON.parse(fs.readFileSync(manifestPath, 'utf8'))
if (recordings.length !== MANUAL_CHAPTERS.length) throw new Error('La grabación no contiene los diez capítulos actuales.')
const recordingsById = new Map(recordings.map(item => [item.id, item]))
if (MANUAL_CHAPTERS.some(chapter => !recordingsById.has(chapter.id))) throw new Error('Falta una pantalla del manual v2.')

const concatLines = ['ffconcat version 1.0']
const subtitleBlocks = ['WEBVTT', '']
const metadataLines = [';FFMETADATA1']
const summary = []
let offsetMs = 0
let cueCount = 0

for (let index = 0; index < MANUAL_CHAPTERS.length; index++) {
  const chapter = MANUAL_CHAPTERS[index]
  const recording = recordingsById.get(chapter.id)
  if (recording.failures?.length) throw new Error(chapter.id + ': hay errores en la captura.')
  if (!Number.isFinite(recording.audioDuration) || recording.audioDuration <= 0) throw new Error(chapter.id + ': falta la duración de la locución.')

  const sourceVideo = path.join(frontendDir, 'public', chapter.video)
  const sourceVtt = path.join(frontendDir, 'public', chapter.subtitles)
  if (!fs.existsSync(sourceVideo) || !fs.existsSync(sourceVtt)) throw new Error(chapter.id + ': falta el MP4 o WebVTT final.')
  const sourceInfo = probe(sourceVideo)
  const sourceDurationMs = Math.round(Number(sourceInfo.format.duration) * 1000)
  const voiceDurationMs = Math.round(recording.audioDuration * 1000)
  const segmentDurationMs = Math.min(sourceDurationMs, voiceDurationMs + pauseMs)
  if (segmentDurationMs <= voiceDurationMs) throw new Error(chapter.id + ': no hay espacio para la pausa entre capítulos.')

  concatLines.push('file ' + concatPath(sourceVideo))
  concatLines.push('outpoint ' + formatFfmpegTime(segmentDurationMs))
  concatLines.push('duration ' + formatFfmpegTime(segmentDurationMs))

  const cues = parseVtt(sourceVtt)
  if (!cues.length) throw new Error(chapter.id + ': no hay subtítulos para consolidar.')
  for (const cue of cues) {
    if (cue.end > voiceDurationMs + 250) throw new Error(chapter.id + ': un subtítulo excede la duración de la voz.')
    if (cue.end <= cue.start) throw new Error(chapter.id + ': hay un subtítulo sin duración.')
    subtitleBlocks.push(formatVtt(offsetMs + cue.start) + ' --> ' + formatVtt(offsetMs + cue.end) + cue.settings)
    subtitleBlocks.push(cue.text)
    subtitleBlocks.push('')
    cueCount++
  }

  const chapterNumber = String(index + 1).padStart(2, '0')
  metadataLines.push('[CHAPTER]')
  metadataLines.push('TIMEBASE=1/1000')
  metadataLines.push('START=' + offsetMs)
  metadataLines.push('END=' + (offsetMs + segmentDurationMs))
  metadataLines.push('title=' + escapeMetadata(chapterNumber + ' · ' + chapter.title))

  summary.push({ id: chapter.id, title: chapter.title, start: offsetMs, duration: segmentDurationMs })
  offsetMs += segmentDurationMs
}

fs.writeFileSync(concatFile, concatLines.join('\n') + '\n', 'utf8')
fs.writeFileSync(outputVtt, subtitleBlocks.join('\n'), 'utf8')
fs.writeFileSync(metadataFile, metadataLines.join('\n') + '\n', 'utf8')

run(ffmpeg, [
  '-hide_banner', '-loglevel', 'error', '-y',
  '-f', 'concat', '-safe', '0', '-i', concatFile,
  '-i', outputVtt,
  '-f', 'ffmetadata', '-i', metadataFile,
  '-map', '0:v:0', '-map', '0:a:0', '-map', '1:0', '-map_chapters', '2',
  '-c:v', 'copy', '-c:a', 'copy', '-c:s', 'mov_text',
  '-metadata', 'title=Manual audiovisual de SIGREC · edición v2',
  '-metadata:s:a:0', 'language=spa', '-metadata:s:s:0', 'language=spa',
  '-disposition:s:0', 'default', '-movie_timescale', '1000', '-movflags', '+faststart', outputVideo
])

const outputInfo = probe(outputVideo)
const video = outputInfo.streams.find(stream => stream.codec_type === 'video')
const audio = outputInfo.streams.find(stream => stream.codec_type === 'audio')
const subtitles = outputInfo.streams.find(stream => stream.codec_type === 'subtitle')
const outputSize = fs.statSync(outputVideo).size
const duration = Number(outputInfo.format.duration)
if (!video || video.codec_name !== 'h264' || video.width < 1920 || video.height < 1080) throw new Error('El maestro no quedó en H.264 Full HD.')
if (!audio || audio.codec_name !== 'aac' || !subtitles || subtitles.codec_name !== 'mov_text') throw new Error('El maestro requiere audio AAC y subtítulos seleccionables.')
const outputChapters = outputInfo.chapters || []
if (outputChapters.length !== MANUAL_CHAPTERS.length) throw new Error('El MP4 no contiene los diez marcadores de capítulo.')
for (let index = 0; index < outputChapters.length; index++) {
  const chapter = outputChapters[index]
  const expected = summary[index]
  const expectedTitle = String(index + 1).padStart(2, '0') + ' · ' + expected.title
  const start = Number(chapter.start_time)
  const end = Number(chapter.end_time)
  if (!Number.isFinite(start) || Math.abs(start - expected.start / 1000) > 0.2) throw new Error(expected.id + ': inicio del marcador de capítulo incorrecto.')
  if (!Number.isFinite(end) || Math.abs(end - (expected.start + expected.duration) / 1000) > 0.2) throw new Error(expected.id + ': fin del marcador de capítulo incorrecto.')
  if (chapter.tags?.title !== expectedTitle) throw new Error(expected.id + ': título del marcador de capítulo incorrecto.')
}
if (outputSize >= maxBytes) throw new Error('El maestro supera el límite de 100 MiB.')
if (Math.abs(duration - offsetMs / 1000) > 1.5) throw new Error('La duración consolidada no coincide con las pausas y capítulos calculados.')

console.log(JSON.stringify({
  video: path.relative(frontendDir, outputVideo),
  subtitles: path.relative(frontendDir, outputVtt),
  durationSeconds: Number(duration.toFixed(2)),
  sizeMiB: Number((outputSize / 1048576).toFixed(2)),
  chapters: summary.length,
  cues: cueCount,
  streams: { video: video.codec_name, audio: audio.codec_name, subtitles: subtitles.codec_name },
  chapterOffsets: summary.map(item => ({ id: item.id, startSeconds: Number((item.start / 1000).toFixed(2)), durationSeconds: Number((item.duration / 1000).toFixed(2)) }))
}, null, 2))
