// Inyecta fixtures del proyecto en una sesión Playwright CLI y bloquea servicios no simulados.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'

const frontendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const repositoryDir = path.resolve(frontendDir, '..')
const artifactDir = path.join(frontendDir, 'artifacts', 'manual-usuario', 'v2', 'registro')
const templatePath = path.join(path.dirname(fileURLToPath(import.meta.url)), 'mock-session.template.js')
const fixtureNames = [
  'cars', 'modulos', 'ambientes', 'elementos', 'bienes', 'eventos', 'inventario-previo',
  'tipos-bien', 'servicios', 'vehiculos', 'itinerarios', 'combustible', 'fotos',
  'intervenciones', 'mantenimientos'
]

function cli(args, allowFailure = false) {
  const command = process.platform === 'win32' ? 'playwright-cli.cmd' : 'playwright-cli'
  const result = spawnSync(command, ['-s=manual-v2', ...args], {
    cwd: frontendDir, encoding: 'utf8', maxBuffer: 24 * 1024 * 1024, shell: process.platform === 'win32'
  })
  if (!allowFailure && result.status !== 0) throw new Error(result.stderr || result.stdout || String(result.error))
  return result.stdout || ''
}

fs.mkdirSync(artifactDir, { recursive: true })
const fixtures = Object.fromEntries(fixtureNames.map(name => [
  name,
  JSON.parse(fs.readFileSync(path.join(frontendDir, 'src', 'data', name + '.json'), 'utf8'))
]))
const template = fs.readFileSync(templatePath, 'utf8')
const code = template.replace('__FIXTURES__', JSON.stringify(fixtures))
const mockPath = path.join(artifactDir, 'mock-session.js')
fs.writeFileSync(mockPath, code, 'utf8')

cli(['close'], true)
cli(['open', 'about:blank'])
const runCode = cli(['run-code', '--filename=' + path.relative(frontendDir, mockPath)])
fs.writeFileSync(path.join(artifactDir, 'mock-session.log'), runCode, 'utf8')
const resultLine = runCode.split(/\r?\n/).find(line => line.startsWith('{"url":'))
if (!resultLine) throw new Error('No se recibió el resumen de la sesión simulada.')
const result = JSON.parse(resultLine)
if (result.blocked.length) throw new Error('La sesión bloqueó peticiones no simuladas: ' + result.blocked.join(', '))
if (!result.ready.toUpperCase().includes('SISTEMA INTEGRADO DE GESTIÓN DE RECURSOS DE CENTROS')) {
  throw new Error('La pantalla Inicio no quedó lista en la sesión Playwright CLI.')
}
console.log('Sesión manual-v2 lista en http://10.101.0.36:9000/sigrec/ con fixtures locales y API aislada.')
