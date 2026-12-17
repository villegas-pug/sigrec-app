// SPEC 041. Carga de datos por pantalla.
// SPEC 044: Inicio ya no es un grupo; su resumen viene calculado del backend (services/resumenInicio.js).
// SPEC 052: solo los catálogos y los tipos de bien se guardan en caché por sesión. Los demás grupos se piden
// cada vez, con la consulta de los filtros de cabecera (`?centro=&anio=&mes=`), para no mostrar datos desactualizados.
import { reactive, ref } from 'vue'
import { api } from 'src/services/api'
import { aplicarCatalogos } from 'src/config/catalogos'
import { aplicarJerarquia } from 'src/services/jerarquiaRest'
import { aplicarInventario, recordarConsultaInventario, registrarRecargaDeCentro } from 'src/services/inventarioRest'
import { fusionarCentro, olvidarFusiones, vaciarColecciones } from 'src/services/fusionCentro'
import { aplicarTiposBien } from 'src/services/tiposBienRest'
import { aplicarColeccion } from 'src/services/coleccionRest'
import { reiniciarResumenInicio } from 'src/services/resumenInicio'
import { claveFiltros, consultaGrupo, reiniciarFiltros } from 'src/composables/useFiltrosCabecera'
import { reiniciarLineaIntervencion } from 'src/composables/useLineaIntervencion'

const COLECCIONES = ['servicios', 'vehiculos', 'itinerarios', 'combustible', 'fotos', 'intervenciones', 'mantenimientos']
// Datos de referencia que cambian poco: se piden una vez por sesión.
const EN_CACHE = new Set(['catalogos', 'tiposBien', 'tiposBien:precios'])
let generacion = 0
// Turno de la última solicitud de cada grupo: una respuesta que llega tarde no pisa a una más reciente.
const turnos = new Map()

// Pide el grupo y devuelve cómo aplicarlo, sin aplicarlo todavía: `asegurarDatos` aplica juntos los grupos de una
// pantalla, para que ninguna vista vea, por ejemplo, la jerarquía de un centro con los hechos de otro.
async function cargarSiVigente (grupo, solicitud, aplicar) {
  const generacionActual = generacion
  const turno = (turnos.get(grupo) ?? 0) + 1
  turnos.set(grupo, turno)
  const datos = await solicitud()
  if (generacionActual !== generacion) throw new Error('La sesión cambió durante la carga.')
  return () => { if (generacionActual === generacion && turnos.get(grupo) === turno) aplicar(datos) }
}

// Cada grupo sabe cómo cargarse con la consulta recibida. `tiposBien:precios` incluye el historial de precios.
const CARGADORES = {
  // Etiquetas y valores de los catálogos del backend; se piden una vez por sesión, en toda pantalla.
  catalogos: () => cargarSiVigente('catalogos', () => api('/catalogos'), aplicarCatalogos),
  jerarquia: (consulta) => cargarSiVigente('jerarquia', () => api('/centros/jerarquia' + consulta), aplicarJerarquia),
  inventario: (consulta) => {
    // Las recargas tras guardar repiten la consulta filtrada de la pantalla.
    recordarConsultaInventario(consulta)
    return cargarSiVigente('inventario', () => api('/bienes/datos' + consulta), aplicarInventario)
  },
  tiposBien: () => cargarSiVigente('tiposBien', () => api('/catalogos/tipos-bien'), (tipos) => aplicarTiposBien(tipos)),
  'tiposBien:precios': () => cargarSiVigente(
    'tiposBien:precios',
    () => Promise.all([api('/catalogos/tipos-bien'), api('/precios')]),
    ([tipos, precios]) => aplicarTiposBien(tipos, precios)
  ),
  ...Object.fromEntries(COLECCIONES.map((nombre) => [nombre, (consulta) => cargarSiVigente(nombre, () => api('/' + nombre + consulta), (datos) => aplicarColeccion(nombre, datos))]))
}

// Un grupo que ya incluye a otro lo cubre (precios incluye tiposBien).
const CUBRE = { tiposBien: ['tiposBien:precios'] }

const cache = new Map()
const completos = new Set()

const claveCubierta = (grupo) => [grupo, ...(CUBRE[grupo] ?? [])].find((clave) => cache.has(clave))

/** ¿Faltan datos por pedir para esos grupos? Los grupos fuera de caché siempre se piden. */
export function faltanDatos (grupos = []) {
  const completo = (grupo) => EN_CACHE.has(grupo) && [grupo, ...(CUBRE[grupo] ?? [])].some((clave) => completos.has(clave))
  return grupos.some((grupo) => !completo(grupo))
}

function cargarEnCache (grupo) {
  const existente = claveCubierta(grupo)
  if (existente) return cache.get(existente)
  const generacionActual = generacion
  // Los grupos en caché son de referencia (catálogos, tipos de bien): se aplican al llegar.
  const promesa = CARGADORES[grupo]().then((aplicar) => {
    aplicar()
    if (generacionActual === generacion) completos.add(grupo)
  }).catch((error) => {
    if (generacionActual === generacion) cache.delete(grupo)
    throw error
  })
  cache.set(grupo, promesa)
  return promesa
}

/**
 * Pide los grupos de una pantalla. Los de caché solo si faltan (un fallo no se guarda: se puede reintentar);
 * los demás siempre, con la consulta de `consultaDe(grupo)`, y se aplican juntos cuando han llegado todos.
 */
// SPEC 058: clave (ruta y filtros) de la pantalla cuyos datos están cargados completos. Cambiar solo la query de
// navegación (?ambiente=, ?bien=, ?registrar=1…) no pide los datos otra vez; cualquier otra carga la invalida.
let pantallaCargada = null


export const pantallaVigente = (clave) => pantallaCargada === clave

export function marcarPantallaCargada (clave) {
  pantallaCargada = clave
}

export async function asegurarDatos (grupos = [], consultaDe = () => '') {
  pantallaCargada = null
  const aplicaciones = await Promise.all(grupos.map((grupo) => {
    if (!CARGADORES[grupo]) throw new Error(`Grupo de datos desconocido: ${grupo}`)
    return EN_CACHE.has(grupo) ? cargarEnCache(grupo).then(() => null) : CARGADORES[grupo](consultaDe(grupo))
  }))
  aplicaciones.forEach((aplicar) => aplicar?.())
}

// SPEC 052: quien carga datos fuera de la pantalla (el buscador global) pide después recargarla con sus filtros.
let recargaPantalla = () => {}

export function alRecargarPantalla (callback) {
  recargaPantalla = callback
}

export function recargarPantalla () {
  return recargaPantalla()
}

// ---------- SPEC 060: carga por centro (Gestión de centros) ----------
// La pantalla se monta con la jerarquía y pide el inventario y las colecciones de cada centro al elegirlo o expandirlo; se
// fusionan en `db` sin tocar los de los demás centros. Un guardado recarga solo el centro activo.
const GRUPOS_CENTRO = {
  inventario: '/bienes/datos', mantenimientos: '/mantenimientos', vehiculos: '/vehiculos',
  servicios: '/servicios', fotos: '/fotos', intervenciones: '/intervenciones'
}
export const modoPorCentro = ref(false)
export const centrosCargados = reactive(new Set())
// Centros en carga: la pantalla muestra el progreso mientras haya alguno.
export const cargandoCentro = ref(false)
let centroActivo = null
let configCentro = null
let claveCentros = null
const enCarga = new Map()
// Se incrementa al descartar los datos cargados: una respuesta que llega después de un reinicio ya no se aplica.
let epocaCentros = 0

/** Descarta los datos de los centros cargados (las colecciones quedan vacías) sin salir del modo. */
export function reiniciarCentrosCargados () {
  epocaCentros++
  vaciarColecciones(['bienes', 'inventarioPrevio', 'eventos', ...Object.keys(GRUPOS_CENTRO).slice(1)])
  centrosCargados.clear()
  enCarga.clear()
}

/** Activa la carga por centro: parte de colecciones vacías (sin datos de otra pantalla). */
export function entrarModoCentro (config) {
  configCentro = config
  if (modoPorCentro.value) return
  reiniciarCentrosCargados()
  claveCentros = claveFiltros()
  modoPorCentro.value = true
  registrarRecargaDeCentro(() => (centroActivo ? cargarCentro(centroActivo, { forzar: true, grupos: ['inventario'] }) : null))
}

export function salirModoCentro () {
  if (!modoPorCentro.value) return
  // Las colecciones quedan parciales: la pantalla no puede darse por cargada al volver.
  pantallaCargada = null
  modoPorCentro.value = false
  centrosCargados.clear()
  enCarga.clear()
  cargandoCentro.value = false
  centroActivo = null
  claveCentros = null
  olvidarFusiones()
  registrarRecargaDeCentro(null)
}

/** Pide (si no está cargado) el inventario y las colecciones del centro y las fusiona en `db`. */
export async function cargarCentro (carId, { forzar = false, grupos = Object.keys(GRUPOS_CENTRO) } = {}) {
  if (!modoPorCentro.value || !carId) return
  centroActivo = carId
  // Con otros filtros de cabecera (año) lo cargado deja de valer.
  if (claveCentros !== claveFiltros()) {
    claveCentros = claveFiltros()
    centrosCargados.clear()
    olvidarFusiones()
  }
  if (!forzar && centrosCargados.has(carId)) return
  const clave = `${carId}|${grupos.join()}|${claveCentros}`
  if (enCarga.has(clave)) return enCarga.get(clave)
  const generacionActual = generacion
  const epocaActual = epocaCentros
  const promesa = (async () => {
    cargandoCentro.value = true
    try {
      const respuestas = await Promise.all(grupos.map((grupo) => api(GRUPOS_CENTRO[grupo] + consultaGrupo(grupo, configCentro, carId))))
      // La sesión o los filtros cambiaron durante la carga: la respuesta ya no vale.
      if (generacionActual !== generacion || epocaActual !== epocaCentros || !modoPorCentro.value || claveCentros !== claveFiltros()) return
      grupos.forEach((grupo, i) => {
        if (grupo === 'inventario') Object.entries(respuestas[i]).forEach(([coleccion, filas]) => fusionarCentro(coleccion, carId, filas))
        else fusionarCentro(grupo, carId, respuestas[i])
      })
      centrosCargados.add(carId)
    } finally {
      enCarga.delete(clave)
      cargandoCentro.value = enCarga.size > 0
    }
  })()
  enCarga.set(clave, promesa)
  return promesa
}

// Un dato que no se puede ubicar por centro (p. ej. un bien restaurado al volver con «Atrás») exige la carga completa.
let completaForzada = false
export const cargaCompletaForzada = () => completaForzada
export const restablecerCargaCompleta = () => { completaForzada = false }
export function forzarCargaCompleta () {
  completaForzada = true
  salirModoCentro()
  return recargaPantalla()
}

/** Olvida lo cargado (cierre de sesión o cambio de usuario). */
export function reiniciarCargaDatos () {
  generacion++
  salirModoCentro()
  pantallaCargada = null
  cache.clear()
  completos.clear()
  recordarConsultaInventario('')
  // SPEC 052: los filtros de cabecera pertenecen a la sesión.
  reiniciarFiltros()
  // SPEC 055: la línea de intervención de la cabecera también pertenece a la sesión.
  reiniciarLineaIntervencion()
  // SPEC 044: el resumen de Inicio también pertenece a la sesión.
  reiniciarResumenInicio()
}
