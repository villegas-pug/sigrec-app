<template>
  <q-page class="sg-page">
    <div class="sg-page__inner">
      <page-header />
      <p class="sg-muted">Consulta general de incidentes, bajas y reposiciones. Las operaciones se realizan desde las fichas de Gestión de centros.</p>

      <registro-no-disponible v-if="hechoNoDisponible" entidad="El hecho" :id="hechoPedido" :volver="{ name: 'incidencias' }" etiqueta-volver="Ver todos los hechos" />

      <!-- SPEC 052: el centro y el periodo de registro vienen de los filtros de cabecera. -->
      <div class="sg-filters">
        <q-select v-model="filtros.ambienteId" :options="opcionesAmbiente" emit-value map-options outlined dense label="Ambiente" :disable="!carContexto" :hint="carContexto ? '' : 'Elija un centro en los filtros'">
          <template #append><boton-dictado v-model="filtros.ambienteId" tipo="opcion" :opciones="opcionesAmbiente" emit-value :disable="!carContexto" /></template>
        </q-select>
        <q-input v-model="filtros.texto" outlined dense clearable label="Recurso (bien, rótulo o ambiente)">
          <template #append><boton-dictado v-model="filtros.texto" /></template>
        </q-input>
        <q-select v-model="filtros.tipo" :options="opcionesTipo" emit-value map-options outlined dense label="Hecho">
          <template #append><boton-dictado v-model="filtros.tipo" tipo="opcion" :opciones="opcionesTipo" emit-value /></template>
        </q-select>
        <q-select v-model="filtros.necesidad" :options="OPCIONES_NECESIDAD" emit-value map-options outlined dense label="Necesidad">
          <template #append><boton-dictado v-model="filtros.necesidad" tipo="opcion" :opciones="OPCIONES_NECESIDAD" emit-value /></template>
        </q-select>
        <div class="row items-center q-gutter-x-sm">
          <filtro-inactivos v-model="mostrarInactivos" />
          <q-btn flat dense color="secondary" icon="filter_alt_off" label="Limpiar filtros" @click="limpiarFiltros" />
        </div>
      </div>

      <section-card titulo="Hechos registrados" :subtitulo="`${plural(resultado.total, 'hecho', 'hechos')} · del más reciente al más antiguo`" sin-relleno>
        <q-linear-progress v-if="cargandoLista" indeterminate color="primary" aria-label="Actualizando la lista de hechos" />
        <div class="sg-table-wrap">
          <table class="sg-table">
            <thead>
              <tr><th scope="col">Fecha</th><th scope="col">Hecho</th><th scope="col">Centro · ubicación</th><th scope="col">Recurso</th><th scope="col">Necesidad</th></tr>
            </thead>
            <tbody>
              <tr v-for="ev in resultado.filas" :key="ev.id" :class="{ 'sg-row--selected': ev.id === eventoId }" :aria-current="ev.id === eventoId ? 'true' : undefined">
                <td>{{ fecha(ev.fecha) }}</td>
                <td>
                  <status-chip v-bind="TIPOS_EVENTO[ev.tipo]" />
                  <status-chip v-if="ev.anulado" v-bind="CHIP_ANULADO" class="q-ml-xs" />
                </td>
                <td>{{ ev.ubicacion }}</td>
                <td><button type="button" class="sg-row-btn" @click="elegirDeLista(ev.id)"><q-icon name="visibility" size="16px" aria-hidden="true" class="q-mr-xs" />{{ ev.titulo }}</button><div class="sg-muted">{{ ev.bienIds.join(', ') }}</div></td>
                <td><status-chip :tono="ev.necesidad.tono" :label="ev.necesidad.label" /></td>
              </tr>
              <tr v-if="!resultado.filas.length && !cargandoLista"><td colspan="5" class="sg-muted">Sin hechos para los filtros seleccionados.</td></tr>
            </tbody>
          </table>
        </div>
        <!-- SPEC 060: la lista llega paginada del servidor (50 hechos por página). -->
        <div v-if="totalPaginas > 1" class="row items-center justify-between q-pa-sm">
          <span class="sg-muted">Mostrando {{ desdeFila }}–{{ hastaFila }} de {{ resultado.total }}</span>
          <q-pagination v-model="pagina" :max="totalPaginas" :max-pages="7" boundary-links direct-links color="primary" aria-label="Páginas de hechos" />
        </div>
      </section-card>

      <div v-if="eventoId && !hechoNoDisponible && !detalleListo" class="q-pa-md row items-center q-gutter-sm sg-muted" role="status">
        <q-spinner color="primary" size="1.5em" aria-hidden="true" />
        <span>Cargando el detalle del hecho…</span>
      </div>
      <detalle-hecho v-if="evento && detalleListo" ref="detalleRef" :evento="evento" @seleccionar="irAHecho">
        <template #acciones><q-btn v-if="anteriorInterno" flat dense no-caps color="secondary" icon="undo" :label="`Volver al hecho ${anteriorInterno.etiqueta}`" @click="regresarAnterior" /></template>
      </detalle-hecho>
    </div>

  </q-page>
</template>

<script setup>
import BotonDictado from 'components/common/BotonDictado.vue'
import { computed, nextTick, reactive, ref, toRef, watch } from 'vue'
import { Notify } from 'quasar'
import { useRoute } from 'vue-router'
import PageHeader from 'components/common/PageHeader.vue'
import SectionCard from 'components/common/SectionCard.vue'
import StatusChip from 'components/common/StatusChip.vue'
import RegistroNoDisponible from 'components/common/RegistroNoDisponible.vue'
import FiltroInactivos from 'components/common/FiltroInactivos.vue'
import { useFiltrosCabecera } from 'src/composables/useFiltrosCabecera'
import { useEstadoNavegacion } from 'src/composables/useEstadoNavegacion'
import { useRecorridoInterno } from 'src/composables/useRecorridoInterno'
import { db } from 'src/services/datos'
import { cargarCentro, centrosCargados, entrarModoCentro, reiniciarCentrosCargados } from 'src/services/cargaDatos'
import { cargarJerarquiaDeCentro, jerarquiaDeCentro, listarHechos } from 'src/services/incidenciasRest'
import DetalleHecho from 'components/bienes/DetalleHecho.vue'
import { TIPOS_HECHO, ESTADOS } from 'src/services/incidencias'
import { CHIP_ANULADO, TIPOS_EVENTO, TODOS } from 'src/config/catalogos'
import { fecha, plural } from 'src/utils/formato'
import { mostrarDetalle, parametro } from 'src/utils/navegacion'

// SPEC 060: la lista (con ubicación y estado de necesidad) la calcula el servidor y llega paginada; esta pantalla ya no descarga
// la jerarquía, el inventario ni los mantenimientos completos. Solo al abrir un hecho se piden los datos de su centro.
const TIPOS_HISTORIAL = TIPOS_HECHO
const POR_PAGINA = 50

// Estados de necesidad: el mismo significado en el listado y en el detalle.
const OPCIONES_NECESIDAD = [
  { label: 'Todas', value: TODOS },
  { label: ESTADOS.pendiente.label, value: 'pendiente' },
  { label: ESTADOS.atendida.label, value: 'atendida' },
  { label: ESTADOS.sin.label, value: 'sin' },
  { label: ESTADOS.anulado.label, value: 'anulado' }
]

const route = useRoute()
// SPEC 052: el centro y el periodo de registro vienen de los filtros de cabecera.
const { filtros: cabecera } = useFiltrosCabecera()
// Los datos del centro del hecho abierto se piden por centro (SPEC 060).
entrarModoCentro(route.meta.filtros)

const carContexto = computed(() => cabecera.centro)

// Opciones del filtro «Ambiente»: salen de la jerarquía del centro elegido (no de la jerarquía completa).
const ambientesDelCentro = ref([])
watch(carContexto, async (carId) => {
  ambientesDelCentro.value = []
  if (!carId) return
  try {
    const j = await jerarquiaDeCentro(carId)
    if (carId !== carContexto.value) return
    const modulos = [...j.modulos].filter((m) => !m.anulacion).sort((a, b) => Number(a.tipo === 'comun') - Number(b.tipo === 'comun'))
    const posicion = new Map(modulos.map((m, i) => [m.id, i]))
    const nombreModulo = new Map(j.modulos.map((m) => [m.id, m.nombre]))
    ambientesDelCentro.value = j.ambientes.filter((a) => !a.anulacion)
      .sort((a, b) => (posicion.get(a.moduloId) ?? 99) - (posicion.get(b.moduloId) ?? 99))
      .map((a) => ({ value: a.id, label: [nombreModulo.get(a.moduloId), a.nombre].filter(Boolean).join(' › ') }))
  } catch (error) {
    if (error.status !== 401) Notify.create({ type: 'negative', message: error.message || 'No se pudieron cargar los ambientes del centro.' })
  }
}, { immediate: true })
const opcionesAmbiente = computed(() => [{ label: 'Todos los ambientes', value: TODOS }, ...ambientesDelCentro.value])
const opcionesTipo = [{ label: 'Todos', value: TODOS }, ...TIPOS_HISTORIAL.map((t) => ({ label: TIPOS_EVENTO[t].label, value: t }))]

const filtros = reactive({ ambienteId: TODOS, texto: '', tipo: TODOS, necesidad: TODOS })
const mostrarInactivos = ref(false)
const pagina = ref(1)
const detalleRef = ref(null)

// Enlace profundo (?hecho=): se selecciona ese hecho; si no existe se avisa y no se elige otro.
const hechoPedido = parametro(route.query.hecho)
const hechoNoDisponible = ref(false)
const eventoId = ref(hechoPedido)

// ---------- Lista en servidor ----------
const resultado = ref({ total: 0, pagina: 1, tamano: POR_PAGINA, filas: [] })
const cargandoLista = ref(false)
const totalPaginas = computed(() => Math.max(1, Math.ceil(resultado.value.total / POR_PAGINA)))
const desdeFila = computed(() => (resultado.value.total ? (resultado.value.pagina - 1) * POR_PAGINA + 1 : 0))
const hastaFila = computed(() => Math.min(resultado.value.pagina * POR_PAGINA, resultado.value.total))

const consultaBase = () => ({
  centro: cabecera.centro ?? undefined,
  anio: cabecera.anio !== TODOS ? cabecera.anio : undefined,
  ambiente: filtros.ambienteId !== TODOS ? filtros.ambienteId : undefined,
  tipo: filtros.tipo !== TODOS ? filtros.tipo : undefined,
  necesidad: filtros.necesidad !== TODOS ? filtros.necesidad : undefined,
  q: filtros.texto || undefined,
  inactivos: mostrarInactivos.value || undefined,
  tamano: POR_PAGINA
})

let turnoLista = 0
let iniciado = false
let sincronizandoPagina = false
async function cargarLista ({ saltarAlHecho = false } = {}) {
  const turno = ++turnoLista
  cargandoLista.value = true
  try {
    const r = await listarHechos({ ...consultaBase(), pagina: pagina.value, hecho: eventoId.value ?? undefined })
    if (turno !== turnoLista) return
    resultado.value = r
    if (saltarAlHecho && r.paginaDelHecho && r.paginaDelHecho !== r.pagina) {
      pagina.value = r.paginaDelHecho
      return
    }
    if (r.pagina !== pagina.value) {
      sincronizandoPagina = true
      pagina.value = r.pagina
      await nextTick()
      sincronizandoPagina = false
    }
    // Sin hecho elegido, o con uno que los filtros excluyen o que ya no existe, se elige el primero de la lista.
    if (!hechoNoDisponible.value && (!eventoId.value || r.paginaDelHecho == null)) eventoId.value = r.filas[0]?.id ?? null
  } catch (error) {
    if (turno === turnoLista && error.status !== 401) Notify.create({ type: 'negative', message: error.message || 'No se pudo cargar la lista de hechos.' })
  } finally {
    if (turno === turnoLista) cargandoLista.value = false
  }
}

function reiniciarPagina () {
  if (pagina.value !== 1) pagina.value = 1
  else cargarLista()
}

// Un cambio de filtro vuelve a la primera página; el texto espera a que se deje de escribir.
let esperaTexto = null
watch(() => filtros.texto, () => {
  if (!iniciado) return
  clearTimeout(esperaTexto)
  esperaTexto = setTimeout(reiniciarPagina, 300)
})
watch([() => filtros.ambienteId, () => filtros.tipo, () => filtros.necesidad, mostrarInactivos, () => cabecera.centro, () => cabecera.anio], () => {
  if (iniciado) reiniciarPagina()
})
watch(pagina, () => {
  if (iniciado && !sincronizandoPagina) cargarLista()
})
// El ambiente pertenece a un centro: al cambiar el centro de la cabecera deja de aplicar.
watch(carContexto, () => { filtros.ambienteId = TODOS })

function limpiarFiltros () {
  hechoNoDisponible.value = false
  Object.assign(filtros, { ambienteId: TODOS, texto: '', tipo: TODOS, necesidad: TODOS })
  mostrarInactivos.value = false
}

// Al volver con «Atrás» se recuperan los filtros propios, la página y el hecho elegido (los de cabecera son globales).
useEstadoNavegacion('incidencias', {
  ambienteId: toRef(filtros, 'ambienteId'),
  texto: toRef(filtros, 'texto'),
  tipo: toRef(filtros, 'tipo'),
  necesidad: toRef(filtros, 'necesidad'),
  mostrarInactivos,
  eventoId,
  pagina
})

// ---------- Detalle del hecho ----------
// `db` solo contiene el centro del hecho abierto: su jerarquía y sus datos se piden al elegirlo.
const carDetalle = ref(null)
const cargandoDetalle = ref(false)
let turnoDetalle = 0
let idEnPreparacion = null
const detalleListo = computed(() => !cargandoDetalle.value && !!carDetalle.value && centrosCargados.has(carDetalle.value))
const evento = computed(() => (detalleListo.value ? db.eventos.find((e) => e.id === eventoId.value) ?? null : null))

async function prepararDetalle (id) {
  if (!id || hechoNoDisponible.value || id === idEnPreparacion) return
  idEnPreparacion = id
  const turno = ++turnoDetalle
  try {
    let carId = resultado.value.filas.find((f) => f.id === id)?.carId
    if (!carId) carId = (await listarHechos({ hecho: id, inactivos: true, tamano: 1 })).hechoCarId
    if (!carId || turno !== turnoDetalle) return
    if (carDetalle.value === carId && centrosCargados.has(carId)) return
    cargandoDetalle.value = true
    if (carDetalle.value !== carId) {
      // Otro centro: se descartan los datos del anterior (sus bienes ya no tendrían ambiente en `db`).
      reiniciarCentrosCargados()
      await cargarJerarquiaDeCentro(carId)
      carDetalle.value = carId
    }
    await cargarCentro(carId)
  } catch (error) {
    if (error.status !== 401) Notify.create({ type: 'negative', message: error.message || 'No se pudo cargar el detalle del hecho.' })
  } finally {
    if (turno === turnoDetalle) cargandoDetalle.value = false
    if (idEnPreparacion === id) idEnPreparacion = null
  }
}
watch(eventoId, (id) => prepararDetalle(id))

// El detalle queda debajo de la tabla: al elegir un hecho se resalta su fila y, si el detalle no está a la vista, se baja hasta él.
async function seleccionar (id) {
  hechoNoDisponible.value = false
  eventoId.value = id
  await prepararDetalle(id)
  await nextTick()
  mostrarDetalle(detalleRef)
}

// Lleva la lista a la página del hecho; si un filtro lo oculta, los limpia primero.
async function irAPaginaDe (id) {
  const r = await listarHechos({ ...consultaBase(), pagina: 1, hecho: id })
  if (r.paginaDelHecho == null) limpiarFiltros()
  else if (pagina.value !== r.paginaDelHecho) pagina.value = r.paginaDelHecho
}

// Hechos visitados desde el historial de un bien, para «Volver al hecho ‹anterior›» (SPEC 011, Ola 5).
const recorrido = useRecorridoInterno('incidencias')
const anteriorInterno = recorrido.anterior

// Salta a un hecho del historial. Antes se recuerdan el hecho y los filtros actuales, para «Volver al hecho ‹anterior›».
async function irAHecho (id) {
  if (evento.value && id !== eventoId.value) {
    recorrido.apilar(
      { eventoId: eventoId.value, filtros: { ...filtros }, mostrarInactivos: mostrarInactivos.value },
      `«${evento.value.titulo}»`
    )
  }
  await irAPaginaDe(id)
  await seleccionar(id)
}

// Elegir un hecho en la tabla es la navegación principal de la pantalla: olvida los saltos anteriores.
function elegirDeLista (id) {
  recorrido.vaciar()
  seleccionar(id)
}

// Restaura el hecho y los filtros propios previos al salto (el centro de la cabecera no cambia con los saltos).
async function regresarAnterior () {
  const previo = recorrido.regresar()
  if (!previo) return
  mostrarInactivos.value = previo.mostrarInactivos
  Object.assign(filtros, previo.filtros)
  await irAPaginaDe(previo.eventoId)
  await seleccionar(previo.eventoId)
}

// ---------- Arranque ----------
async function iniciar () {
  if (hechoPedido && eventoId.value === hechoPedido) {
    try {
      const r = await listarHechos({ hecho: hechoPedido, inactivos: true, tamano: 1 })
      if (!r.hechoCarId) {
        hechoNoDisponible.value = true
        eventoId.value = null
      } else if (r.hechoAnulado) {
        // Un hecho anulado pedido por enlace solo se ve con los inactivos.
        mostrarInactivos.value = true
      }
    } catch (error) {
      if (error.status !== 401) Notify.create({ type: 'negative', message: error.message || 'No se pudo consultar el hecho.' })
    }
  }
  await cargarLista({ saltarAlHecho: true })
  iniciado = true
  prepararDetalle(eventoId.value)
}
iniciar()
</script>
