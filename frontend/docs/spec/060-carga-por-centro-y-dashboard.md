# SPEC 060 — Carga por centro, servicio de dashboard y lista de hechos en servidor

Continúa las [SPEC 058](058-optimizacion-carga-datos.md) y [SPEC 059](059-ux-inicio-centros-incidencias.md). Donde difieran, prevalece esta.

## Problema
Tras las SPEC 058 y 059 los menús **Inicio**, **Gestión de centros** e **Incidencias, bajas y reposiciones** siguen lentos. Las rondas anteriores quitaron CPU repetida, pero el coste dominante persiste: traer, mapear, transferir y volver reactivos ~29 000 bienes y todos los hechos de los 66 centros, y repetirlo tras cada guardado. Las tres pantallas muestran poco (un centro, ~66 filas, 50 hechos) pero leen toda la base.

## Principios
- No romper funcionalidades; «Todos los centros» sigue siendo el valor por defecto.
- Datos del modelo intactos; contratos REST existentes sin cambios (los nuevos son aditivos).
- Cada fase se mide antes y después con las mismas pantallas y datos.

## Diseño

### A. Gestión de centros: carga por centro
- La pantalla se monta con `jerarquia` (centros, módulos, ambientes, elementos). El inventario y las colecciones del centro (`inventario`, `mantenimientos`, `vehiculos`, `servicios`, `fotos`, `intervenciones`) se piden con `?centro=<id>` al seleccionar/expandir un centro (el árbol ya abre uno solo) y se **fusionan** en `db` (ids aportados por centro; recargar un centro reemplaza solo los suyos).
- Un guardado recarga únicamente el centro afectado (hoy recarga `/bienes/datos` completo).
- Enlaces profundos: `?car=`, `?modulo=`, `?ambiente=` cargan su centro (sale de la jerarquía); `?bien=`, `?hecho=`, `?novedad=`, `?mantenimiento=`, `?registrar=1`, `?consulta=` conservan la carga completa actual.
- Con un centro fijado en la cabecera el comportamiento no cambia.
- Granularidad por centro y no por módulo: los repositorios y los hechos cuelgan del centro y un centro tiene ~440 bienes.
- B. `arbolDeCentros` construye ambientes y bienes solo del centro expandido.

### D. Inicio: servicio de dashboard con modelo de lectura propio
- Lectura ligera (proyecciones, sin entidades ni mappers) con solo las columnas que usa `CalculoInicio`.
- Instantánea compartida (*stale-while-revalidate*, *single-flight*): `sigrec.inicio.cache-segundos` (por defecto 30; 0 = sin caché); cualquier escritura de la API la invalida; cambia al cambiar de día; calentamiento al arrancar.
- Contrato de `GET /inicio/resumen` sin cambios.

### E. Incidencias: lista paginada en servidor
- `GET /api/v1/incidencias/hechos` con filtros y paginación de 50; incluye ubicación, bienes (id y nombre) y estado de necesidad calculado en servidor (mismas reglas que `estadoNecesidad`). La pantalla deja de cargar el inventario; el detalle reutiliza `cargarCentro` y `DetalleHecho` sin cambios.
- Prueba de equivalencia del estado de necesidad hecho a hecho (cliente vs. servidor).

## Orden
0. Línea base → 1. A+B → medir → 2. D → medir → 3. E → medir.

## Línea base (16-dic-2026, antes de implementar; Chrome headed 1600×900, SRH simulado, datos reales de dev)
Tiempo hasta pantalla usable (recarga completa de la SPA, «Todos los centros»):

| Pantalla | Hasta usable | Peticiones dominantes |
|---|---|---|
| Inicio | 6,2 s | `/inicio/resumen` 5,1 s (3 KB) |
| Gestión de centros | 13,9 s | `/bienes/datos` 8,6 s (536 KB gzip, 10,8 MB sin comprimir) + 7 colecciones + ~5 s de proceso en el navegador |
| Incidencias | 9,9 s | `/bienes/datos` 9,1 s |

Servidor (curl, sin navegador): `/centros/jerarquia` 0,6 s (434 KB), `/bienes/datos` 4,0 s, `/inicio/resumen` 4,2 s. Los tiempos varían entre ejecuciones (p. ej. `/bienes/datos` 3,9–9,1 s) por la carga de la máquina de desarrollo.

## Mediciones
**Fase A+B (Gestión de centros), mismo equipo y datos:** hasta usable 13,9 s → **2,3 s**. Pide `jerarquia` y, del centro elegido, `/bienes/datos?centro=116` (15 KB en vez de 536 KB) y las 5 colecciones. Expandir o elegir otro centro: una ronda de 6 peticiones por centro. Verificado: expandir/elegir centros, volver desde Manual e Incidencias (recarga limpia), enlace `?ambiente=` (carga su centro), sin errores de consola. Hallazgo corregido durante la validación: al volver desde una pantalla sin datos (Manual, Inicio) el marcador de «pantalla cargada» seguía vigente y no se reactivaba la carga por centro.

**Fase D parcial (Inicio, instantánea compartida):** `/inicio/resumen` 6,2 s en frío → **0,25 s** con instantánea vigente; JSON byte a byte idéntico al de la línea base; una escritura (aunque falle con 400) la invalida y el siguiente ingreso recalcula (5,1 s). Pendiente de D: lectura ligera (reduce el cálculo en frío) y calentamiento al arrancar.

**Fase E (Incidencias paginada en servidor):** hasta usable 9,9 s → **0,14–0,37 s**. Al entrar solo pide `/incidencias/hechos?pagina=1&tamano=50` (26 ms); ya no descarga `/centros/jerarquia` completa, `/bienes/datos` global ni `/mantenimientos`. Al abrir un hecho pide la jerarquía y las colecciones de **su** centro (`?centro=`), y el detalle (`DetalleHecho`) se reutiliza sin cambios. Verificado: `?hecho=` válido e inexistente, filtro de texto con y sin resultados, recarga desde otra pantalla, sin errores de consola. La instantánea (`CalculoInicio.Calculo`: resumen + `IndiceHechos`) se comparte con Inicio, así que la primera petición tras una escritura o un reinicio paga el cálculo en frío (2,8–5 s) y las siguientes son inmediatas.

**Medición final (equipo y datos de dev):** Inicio 3,7 s en frío (0,25 s con instantánea vigente) · Gestión de centros 1,2–2,3 s · Incidencias 0,14–0,37 s. Backend: 43/43 pruebas.

**Cálculo en frío (fase D, cierre):** el frío medido en el servidor es 3,9 s: lectura del inventario 2,4 s (consulta de 28 898 bienes a Oracle 2,2 s; el mapeo solo 0,17 s), jerarquía 0,3 s y cálculo 0,8 s. La consulta es el piso mientras Oracle no tenga índices (F), así que en vez de una lectura ligera de beneficio marginal se elimina la espera: (1) **calentamiento** al arrancar y tras una escritura, con 3 s de espera para agrupar ráfagas (`CalentadorResumenInicio`, `sigrec.inicio.calentamiento-espera-segundos`); (2) **instantánea caducada por tiempo** servida al instante mientras otro hilo la renueva (con `autorizacion=false`; con autorización activa el recálculo sigue siendo síncrono). Medido: primera petición tras arrancar 0,24 s; caducada 0,23 s; 40 peticiones simultáneas, máximo 0,24 s; JSON idéntico. Queda la espera solo para quien consulte en los ~3–7 s posteriores a una escritura. 44/44 pruebas.

**Desviación conocida (estado de necesidad):** el servidor calcula las necesidades sobre todos los hechos y aplica después el filtro de periodo; el cliente anterior lo hacía sobre los hechos ya filtrados por año. Con «Año = Todos» (por defecto) el resultado es idéntico (comparado hecho a hecho con las reglas reales de la SPA: 0 diferencias). Con un año elegido, una reposición de otro año ahora sí marca como atendida una baja del año filtrado.

## Riesgos
- Fusión parcial de `db`: otras pantallas leen colecciones completas → carga completa al entrar y reinicio de los centros cargados.
- Datos obsoletos: los centros cargados se olvidan al salir de la pantalla (SPEC 052).
- Cambios hechos fuera de la app se ven en ≤ `cache-segundos` en Inicio.
- Equivalencia del estado de necesidad cliente/servidor (Incidencias).
