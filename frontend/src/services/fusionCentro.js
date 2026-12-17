// SPEC 060. Fusiona en `db` los registros de un centro cargado bajo demanda, sin tocar los de los demás centros.
// Se recuerda qué ids aportó cada centro a cada colección: al volver a cargar el centro se retiran los suyos y entran los nuevos.
// Conserva la identidad de los objetos que ya tienen las pantallas (como `aplicarInventario`).
import { db } from './datos'

const idsPorCentro = new Map()

export function fusionarCentro (coleccion, carId, filas) {
  const clave = `${coleccion}|${carId}`
  const lista = db[coleccion]
  const previos = idsPorCentro.get(clave) ?? new Set()
  const nuevosIds = new Set(filas.map((f) => f.id))
  const existentes = new Map()
  const resto = []
  for (const item of lista) {
    // Un registro creado en esta sesión (sin ids recordados) que ahora llega del servidor se reutiliza, no se duplica.
    if (previos.has(item.id) || nuevosIds.has(item.id)) existentes.set(item.id, item)
    else resto.push(item)
  }
  const registros = filas.map((registro) => {
    const anterior = existentes.get(registro.id)
    if (!anterior) return registro
    for (const campo of Object.keys(anterior)) {
      if (!Object.hasOwn(registro, campo)) delete anterior[campo]
    }
    return Object.assign(anterior, registro)
  })
  const todos = [...resto, ...registros]
  lista.length = 0
  // En bloques, sin pasar decenas de miles de argumentos a `push`.
  for (let desde = 0; desde < todos.length; desde += 5000) lista.push(...todos.slice(desde, desde + 5000))
  idsPorCentro.set(clave, nuevosIds)
}

/** Olvida los ids aportados por los centros (cambio de pantalla, de filtros o de sesión). */
export function olvidarFusiones () {
  idsPorCentro.clear()
}

/** Vacía las colecciones indicadas y olvida las fusiones: punto de partida limpio de la carga por centro. */
export function vaciarColecciones (colecciones) {
  for (const coleccion of colecciones) db[coleccion].length = 0
  idsPorCentro.clear()
}
