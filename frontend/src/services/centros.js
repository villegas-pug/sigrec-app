// SPEC 033: accesos a los datos de centros que tienen colección propia en el modelo ER.
// Devuelven la misma forma y el mismo orden que cuando estaban anidados en su registro padre, para que la interfaz no cambie.
import { computed } from 'vue'
import { db, ambientePorId, vigente } from './datos'

// ---------- Hechos y novedades (SGR_INCIDENTE) ----------

const esNovedad = (evento) => evento.clase === 'novedad'

// SPEC 034: las verificaciones de la carga inicial solo se consultan desde verificacionDe.
// SPEC 059: se calcula una vez y se invalida sola al cambiar `db.eventos`. Antes cada llamada recorría todos los eventos,
// y se llamaba una vez por bien. Los consumidores solo filtran o buscan: no deben mutar la lista.
const registrados = computed(() => db.eventos.filter((e) => !esNovedad(e) && e.cargaInicial !== true))
export const eventosRegistrados = () => registrados.value

// Reposición vigente por bien repuesto (la primera registrada).
const reposicionPorBienAnterior = computed(() => {
  const indice = new Map()
  for (const e of registrados.value) {
    if (e.tipo === 'reposicion' && vigente(e) && !indice.has(e.bienAnteriorId)) indice.set(e.bienAnteriorId, e)
  }
  return indice
})
export const reposicionVigenteDe = (bienId) => reposicionPorBienAnterior.value.get(bienId) ?? null

// Novedades de un ambiente en orden de registro.
// SPEC 059: índice por ambiente (antes un recorrido de todos los eventos por cada ambiente).
const novedadesPorAmbiente = computed(() => {
  const indice = new Map()
  for (const e of db.eventos) {
    if (!esNovedad(e)) continue
    const lista = indice.get(e.ambienteId)
    if (lista) lista.push(e)
    else indice.set(e.ambienteId, [e])
  }
  return indice
})
export const novedadesDe = (ambienteId) => [...(novedadesPorAmbiente.value.get(ambienteId) ?? [])]

export const novedadPorId = (id) => db.eventos.find((e) => esNovedad(e) && e.id === id) ?? null

// ---------- Intervenciones (SGR_INTERVENCION) ----------

// Del más reciente registrado al más antiguo, como el antiguo `ambiente.intervenciones`.
export const intervencionesDe = (ambienteId) => db.intervenciones.filter((i) => i.ambienteId === ambienteId)

// ---------- Fotografías (SGR_FOTO) ----------

// Arco exclusivo: una foto es de un centro, de un ambiente o de un bien. La galería del centro incluye las de sus ambientes.
export const centroDeFoto = (foto) => foto.carId ?? ambientePorId(foto.ambienteId)?.carId ?? null

export const fotosDe = ({ carId = null, bienId = null } = {}) =>
  bienId ? db.fotos.filter((f) => f.bienId === bienId) : db.fotos.filter((f) => !f.bienId && centroDeFoto(f) === carId)

// ---------- Elementos evaluados (SGR_ELEMENTO) ----------

const CLAVE_OBJETIVO = { centro: 'carId', modulo: 'moduloId', ambiente: 'ambienteId' }
const filasDe = (tipo, id) => db.elementos.filter((e) => e[CLAVE_OBJETIVO[tipo]] === id)

// `{ clave: condición }` de los elementos evaluados; null si no hay ninguno (no informado).
export function estadoElementosDe (tipo, id) {
  const evaluados = filasDe(tipo, id).filter((e) => e.condicion)
  return evaluados.length ? Object.fromEntries(evaluados.map((e) => [e.clave, e.condicion])) : null
}

// Elementos agregados al registro, en el orden en que se agregaron: `[{ key, label }]`.
export const elementosAdicionalesDe = (tipo, id) =>
  filasDe(tipo, id).filter((e) => e.nombre).map((e) => ({ key: e.clave, label: e.nombre, icono: e.icono || 'category' }))
