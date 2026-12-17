import { Notify } from 'quasar'
import { api } from './api'
import { db } from './datos'

// SPEC 052: última consulta filtrada de la pantalla; las recargas tras guardar la repiten.
let consultaVigente = ''

export function recordarConsultaInventario (consulta) {
  consultaVigente = consulta
}

// SPEC 060: con la carga por centro (Gestión de centros), tras guardar solo se recarga el centro activo.
let recargaDeCentro = null

export function registrarRecargaDeCentro (recarga) {
  recargaDeCentro = recarga
}

export async function cargarInventario () {
  if (recargaDeCentro) return recargaDeCentro()
  aplicarInventario(await api('/bienes/datos' + consultaVigente))
}

// Conserva la identidad de los objetos que ya tienen las pantallas y actualiza sus campos.
export function aplicarInventario (inventario) {
  for (const [coleccion, datos] of Object.entries(inventario)) {
    const anteriores = new Map(db[coleccion].map((item) => [item.id, item]))
    const registros = datos.map((registro) => {
      const anterior = anteriores.get(registro.id)
      if (!anterior) return registro
      for (const campo of Object.keys(anterior)) {
        if (!Object.hasOwn(registro, campo)) delete anterior[campo]
      }
      return Object.assign(anterior, registro)
    })
    // SPEC 059: en bloques, sin pasar decenas de miles de argumentos a `splice` (el motor limita el tamaño de la llamada).
    const destino = db[coleccion]
    destino.length = 0
    for (let desde = 0; desde < registros.length; desde += 5000) destino.push(...registros.slice(desde, desde + 5000))
  }
}

export async function escribirInventario (ruta, body, method = 'POST') {
  const registro = await api(ruta, { method, body })
  try {
    await cargarInventario()
  } catch (error) {
    if (error.status !== 401) Notify.create({ type: 'warning', message: 'Se guardó el registro. Recargue la página para actualizar la vista.' })
  }
  return registro
}
