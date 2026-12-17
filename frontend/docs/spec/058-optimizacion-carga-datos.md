# SPEC 058. Optimización de la carga de datos tras la carga masiva

## Contexto

Tras la carga masiva (más de 66 centros, 1661 ambientes y 28 898 bienes, sin índices en Oracle) todas las peticiones pesadas
son lentas. `/catalogos` y `/centros/buscar` no lo son, así que el problema es el trabajo de cada petición, no el pool.
El modelo de datos no se modifica.

## Causa raíz

Lecturas sin acotar, con consultas por fila (N+1), sobre tablas sin índices:

- `InventarioConsultaImpl.hechos()` lanzaba una consulta por incidente (2), baja y reposición.
- Con `sigrec.security.autorizacion=false` toda lectura es global; los filtros de centro y periodo se aplican en Java.
- El cálculo de Inicio recorría todos los hechos y elementos por cada ambiente y módulo.
- La SPA volvía a pedir todos los grupos en cada cambio de query (`?ambiente=`, `?bien=`, `?registrar=1`).

## Fase 1 (esta SPEC)

| # | Cambio | Archivos |
|---|---|---|
| 1 | Implicados y atenciones por lote (bloques de 900 ids), sin consulta por hecho | `InventarioConsultaImpl`, `BienImplicado*Repository`, `Atencion*Repository` |
| 2 | `default_batch_fetch_size: 100` y `jdbc.fetch_size: 500` | `application.yml` |
| 3 | Un cambio solo de query de navegación no recarga los datos de la pantalla | `MainLayout.vue`, `services/cargaDatos.js` |
| 4 | Índices por clave en el contexto de Inicio (novedades por ambiente, elementos por centro, módulo y ambiente) | `inicio/calculo/Contexto`, `SituacionCentros` |
| 5 | Compresión de las respuestas JSON | `application.yml` |

Los resultados no cambian: solo cambia cómo se obtienen. Las pruebas `EquivalenciaInicioTest`, `EquivalenciaJerarquiaTest` y
`ResumenJerarquiaTest` deben seguir pasando.

### Regla del punto 3

`cargaDatos.js` guarda la clave `ruta|centro|año` de la última pantalla cargada completa. `MainLayout` no pide datos si la
nueva URL tiene la misma clave. Cualquier otra carga (`asegurarDatos`: buscador, avisos de Inicio, cambio de filtros) y el
cierre de sesión invalidan la clave.

## Fase 2 (implementada parcialmente)

| # | Cambio | Estado |
|---|---|---|
| 6 | Con centro (o centros) en el filtro, servicios, intervenciones y fotos consultan solo esos centros en SQL. `FiltroConsulta.codigosAcotados()`; el filtro en memoria se mantiene como comprobación final. | Hecho. Sin centro (vista por defecto) no cambia: lee todo. |
| 8 | `Acceso.concesiones()` se calcula una vez por petición (atributo de la petición). | Hecho |
| 10 | El aviso de mantenimiento de Inicio pide solo los datos de su centro (`?centro=`). | Hecho para mantenimientos. Los avisos de servicios no traen centro y siguen igual. |
| 6b | Periodo en el `WHERE`; centro en SQL para vehículos, itinerarios, combustible y mantenimientos. | Pendiente: exige consultas nuevas en tres capas de repositorio por entidad. |
| 7 | Proyección sin LOB en itinerarios y fotos. | Pendiente: la geometría la usan el diálogo y la ficha; requiere endpoint por id y cambios en ambos. En fotos solo se lee el localizador del BLOB (coste bajo). |
| 9 | Aplicar la respuesta de escritura en vez de recargar el inventario. | Pendiente: las ~20 escrituras tienen efectos en cascada (bajas, asociaciones, traslados) y sus respuestas no devuelven todo lo afectado; exige cambiar el contrato del API. |

## Fase 3

### 3-A. Buscador global en el servidor (implementado)

- Backend: `GET /api/v1/busqueda?q=` (`BusquedaGlobalController`, `BusquedaGlobalRepository`). Busca por palabras, sin tildes,
  en centros, módulos, ambientes, bienes, vehículos y servicios vigentes del ámbito. Devuelve como máximo 12 resultados
  ordenados por relevancia (rótulo exacto, rótulo que empieza igual, título que empieza igual, resto).
- Frontend: `BuscadorGlobal.vue` consulta con 250 ms de espera y descarta respuestas tardías. Ya no pide colecciones al abrirse
  ni recarga la pantalla al cerrarse. Solo carga `tiposBien` (caché de sesión) y los tipos de bien se buscan en el cliente.
- Cambios visibles: el detalle de un bien ya no muestra su condición/situación; «Informar pago» lleva a la ficha del servicio, no
  al primer período por informar. El ámbito se limita con las concesiones de centro (`consultaCentros`).

### 3-B. Índices del cliente (hallazgo de la validación, implementado)

El perfil del navegador mostró que abrir un ambiente congelaba la pantalla más de 2 minutos: `bienesDeAmbiente` filtraba los
28 898 bienes a través del proxy reactivo de Vue por cada fila de ambiente, y `situacionDe` buscaba la baja de cada bien en todos
los eventos. `services/datos.js` usa ahora índices `computed` (búsqueda por id, bienes por ambiente y primera baja por bien).
Mismos resultados; se recalculan solos cuando cambian los datos.

## Validación (2026-12-16, BD de desarrollo, solo lectura)

| Medida | Antes | Después |
|---|---|---|
| `GET /bienes/datos` (JSON idéntico) | ~8,8 s | ~3,0 s |
| `GET /inicio/resumen` (JSON idéntico) | ~7,0 s | ~2,9 s |
| `/bienes/datos` transferido con gzip | 10,7 MB | 0,54 MB |
| Abrir un ambiente (`?ambiente=`) en Gestión de centros | 146 s, 7 peticiones | 1,8 s, 0 peticiones |
| Abrir el buscador | descarga de colecciones | 0 peticiones; busca con `/busqueda` (~150 ms) |

Tests del backend: 37 de 37. Se añadió `@MockBean BusquedaGlobalRepository` a `Stage1SecurityTest`, como los demás repositorios.
Recorrido por Inicio, Gestión de centros, Incidencias, Necesidades, Inventario, Servicios y Vehículos sin errores de consola.

### Pendiente
- `Necesidades` pinta unos 4,4 millones de caracteres (~28 s): candidata a paginación o scroll virtual.
- **Fase 3:** carga por nodo en Gestión de centros; inventario, necesidades e incidencias paginados en el servidor; historial del
  bien al abrir la ficha; buscador global en el servidor; Inicio con agregados SQL.
- Condición: «Todos los centros» sigue siendo la vista por defecto (decisión del usuario).

## Fuera de alcance (hallazgos)

- No hay índices en Oracle (FK, `FEC_REGISTRA`, filtros de anulación) ni se conoce el estado de las estadísticas del optimizador.
- `application-dev.yml` contiene una contraseña de BD en texto plano.
- El proxy de la intranet no está en el repositorio (compresión desconocida).

## Verificación

Sin ejecutar nada por defecto. Con autorización: línea base y comparación de sentencias SQL por petición de `/bienes/datos`
(debe ser constante, sin crecer con los hechos), peticiones al abrir un detalle con `?ambiente=` (debe ser 0) y bytes
transferidos con compresión.
