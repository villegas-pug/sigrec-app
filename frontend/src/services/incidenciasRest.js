// SPEC 060. Lista paginada de hechos (incidentes, bajas y reposiciones) calculada en el servidor.
import { api } from './api'
import { aplicarJerarquia } from './jerarquiaRest'

/**
 * @param {object} p centro, anio, ambiente, tipo, necesidad, q, inactivos, pagina, tamano, hecho
 * @returns {Promise<{ total, pagina, tamano, filas, hechoCarId, hechoAnulado, paginaDelHecho }>}
 */
export function listarHechos (p = {}) {
  const params = new URLSearchParams()
  for (const [clave, valor] of Object.entries(p)) {
    if (valor !== undefined && valor !== null && valor !== '') params.set(clave, String(valor))
  }
  return api(`/incidencias/hechos?${params}`)
}

/** Jerarquía de un solo centro (centro, módulos, ambientes y elementos); no toca `db`. */
export const jerarquiaDeCentro = (carId) => api(`/centros/jerarquia?centro=${encodeURIComponent(carId)}`)

/** Deja en `db` la jerarquía del centro (la pantalla solo necesita el centro del hecho abierto). */
export async function cargarJerarquiaDeCentro (carId) {
  aplicarJerarquia(await jerarquiaDeCentro(carId))
}
