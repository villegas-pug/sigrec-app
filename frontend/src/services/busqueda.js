// Buscador global (SPEC 011, Ola 3). SPEC 058: la búsqueda se hace en el servidor (`GET /busqueda?q=`); la SPA ya no
// descarga las colecciones para indexarlas. Aquí solo se convierten los resultados en entradas con su destino (enlace profundo)
// y sus atajos. Funciones puras: el ámbito y los accesos los decide quien llama.
import { vigente } from './datos'
import { normalizar } from 'src/utils/interpretacionVoz'
import { TIPOS_SERVICIO } from 'src/config/catalogos'

const ICONOS = { centro: 'home_work', modulo: 'cottage', ambiente: 'meeting_room', bien: 'label', vehiculo: 'directions_car', servicio: 'receipt_long' }

/**
 * Entrada del buscador a partir de un resultado del servidor `{ tipo, id, titulo, detalle, carId, extra }`.
 * Cada entrada: { clave, tipo, id, titulo, detalle, icono, destino: { name, query }, acciones }.
 * `acciones`: atajos [{ label, icono, permiso, destino }]; quien llama muestra solo los que el perfil puede hacer.
 */
export function entradaDeResultado (r) {
  const base = { clave: `${r.tipo}-${r.id}`, tipo: r.tipo, id: r.id, titulo: r.titulo, detalle: r.detalle, icono: ICONOS[r.tipo] ?? 'search' }
  switch (r.tipo) {
    case 'centro':
      return { ...base, destino: { name: 'centros', query: { car: r.id } },
        acciones: [{ label: `Registrar mantenimiento en ${r.titulo}`, icono: 'build', permiso: 'mantenimiento.registrar', destino: { name: 'centros', query: { car: r.id, tab: 'seguridad' } } }] }
    case 'modulo':
      return { ...base, icono: /uso común/i.test(r.detalle ?? '') ? 'groups' : 'cottage', destino: { name: 'centros', query: { modulo: r.id } } }
    case 'ambiente':
      return { ...base, destino: { name: 'centros', query: { ambiente: r.id } },
        acciones: [{ label: `Registrar bien en ${r.titulo} (${r.detalle})`, icono: 'playlist_add', permiso: 'bien.registrar', destino: { name: 'centros', query: { ambiente: r.id, registrar: '1' } } }] }
    case 'bien':
      return { ...base, destino: { name: 'centros', query: { bien: r.id } } }
    case 'vehiculo':
      return { ...base, destino: { name: 'vehiculos', query: { car: r.carId, vehiculo: r.id } },
        acciones: [{ label: `Registrar itinerario de ${r.id} (${r.detalle})`, icono: 'add_road', permiso: 'itinerario.registrar', destino: { name: 'itinerarios', query: { vehiculo: r.id } } }] }
    case 'servicio': {
      const tipo = TIPOS_SERVICIO[r.extra] ?? r.extra
      const destino = { name: 'servicios', query: { car: r.carId, servicio: r.id } }
      return { ...base, titulo: `${tipo} · ${r.titulo ?? ''}`, destino,
        acciones: [{ label: `Informar pago de ${tipo} (${(r.detalle ?? '').split(' · ')[0]})`, icono: 'payments', permiso: 'servicio.periodo', destino }] }
    }
    default:
      return null
  }
}

/** Tipos de bien (catálogo ya en la SPA) que coinciden con todas las palabras de la consulta. */
export function entradasDeTiposBien (tiposBien, consulta, limite = 3) {
  const palabras = normalizar(consulta).split(' ').filter(Boolean)
  if (!palabras.length) return []
  return tiposBien.filter(vigente)
    .filter((t) => palabras.every((p) => normalizar(`${t.id} ${t.nombre}`).includes(p)))
    .slice(0, limite)
    .map((t) => ({ clave: `tipo-${t.id}`, tipo: 'tipo', id: t.id, titulo: t.nombre, detalle: 'Tipo de bien · consulta por centro', icono: 'travel_explore', destino: { name: 'inventario', query: { tipo: t.id } } }))
}

/**
 * Rótulo leído de un código (QR o de barras). Acepta el rótulo tal cual o un enlace de SIGREC con `?bien=`.
 * Devuelve el texto en mayúsculas y sin espacios, o null si está vacío.
 */
export function rotuloDesdeCodigo (texto) {
  const crudo = String(texto ?? '').trim()
  if (!crudo) return null
  const enlace = crudo.match(/[?&]bien=([^&#]+)/)
  return decodeURIComponent(enlace ? enlace[1] : crudo).trim().toUpperCase().replace(/\s+/g, '')
}
