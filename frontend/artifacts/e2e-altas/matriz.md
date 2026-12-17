# E2E de altas y adiciones (16-dic-2026)

Entorno: SPA `http://10.101.0.36:9000/sigrec/`, backend dev (4006) sobre la Oracle dev compartida. Ingreso real por `?p=` (usuario de la intranet) para las pantallas del menú de su perfil; Necesidades/Inventario con SRH simulado, porque el perfil real no las incluye. Todos los datos de prueba llevan `ZZ-E2E` y viven en el centro **118**.

Cada caso se ejecutó por la UI (Playwright headed) y verificó: aviso de éxito, petición `POST/PUT` con 2xx, recarga solo de `?centro=118` cuando corresponde, aparición en la UI y en la API, y consola sin errores.

| # | Pantalla | Caso | Resultado |
|---|---|---|---|
| 1 | Gestión | Registrar módulo | OK (201, `118-M01`) |
| 2 | Gestión | Registrar ambiente | OK (`118-A01`) |
| 3 | Gestión | Registrar bien (rótulo sugerido, condición obligatoria) | OK (`118-A01-CA01`), solo recarga `/bienes/datos?centro=118` |
| 4 | Gestión | Registrar componente (bien con «Componente de») | OK (`118-A01-CA03`) |
| 5 | Gestión | Registrar extintor (bien tipo Extintor) | OK (`118-A01-EX01`) |
| 6 | Gestión | Registrar incidente sobre un bien | OK; aparece «Pendiente» al instante en `/incidencias/hechos` |
| 7 | Gestión | Registrar novedad de ambiente (con bien afectado) | OK |
| 8 | Gestión | Actualizar incidente | OK (PUT 200) |
| 9 | Gestión | Dar de baja un bien | OK |
| 10 | Gestión | Registrar reposición | OK; baja e incidente pasan a «Atendida» |
| 11 | Gestión | Informar verificación (bien) | OK |
| 12 | Gestión | Verificar ambiente (recorrido, 2 bienes) | OK (`POST /bienes/verificaciones`) |
| 13 | Gestión | Registrar fumigación y mantenimiento | OK (2 × 201) |
| 14 | Gestión | Foto de centro y foto de bien (multipart) | OK; el contenido se sirve |
| 15 | Gestión | Registrar intervención | OK |
| 16 | Servicios | Servicio, hecho de servicio, período | OK (201, 200, 200); sellado con el usuario real |
| 17 | Movilidad | Vehículo, itinerario, ejecución, carga de combustible | OK |
| 18 | Necesidades | Tipo de bien y precio referencial | OK (201, 200); «Camarote 1/1» refleja la necesidad pendiente |
| 19 | Incidencias | Lista paginada, filtros (necesidad, texto, ambiente), detalle, `?hecho=` | OK, sin errores |
| 20 | Inicio | Refleja +2 bienes activos y 2 verificados; 0,22 s con la instantánea vigente | OK |
| 21 | Transversal | Equivalencia del estado de necesidad servidor vs. cliente con pendiente, baja y reposición reales | 0 diferencias (3 mediciones) |
| 22 | Reglas | Anular bien con componente, ambiente con bienes, módulo con ambientes | 409 (correcto) |
| 23 | Reglas | Reactivar módulo → ambiente → bien | OK (200) |

## Hallazgos (ninguno es regresión de las optimizaciones)
1. **No hay alta de centro en la UI**: `CentroDialog.vue` no lo usa ningún componente y `registrarCentro` solo existe en `acciones.js`. El alta exige además una unidad orgánica real de SRH. No se probó.
2. **Una reposición no se puede anular** cuando el bien nuevo ya tiene historia vigente (verificación o asociación de componente): `PatrimonioServiceImpl.tieneHechos`. Como esa historia no tiene reversión en la API, la cadena baja → reposición → bien repuesto de la prueba quedó vigente.
3. El perfil real del usuario no incluye Necesidades/Inventario en el menú (se rige por la base de datos).
4. Los guiones de `frontend/e2e/*.cjs` son anteriores a la SPEC 039 (usan login y CSRF): están obsoletos.
5. Una petición a `/inicio/resumen` hecha mientras el calentamiento recalcula (los ~7 s posteriores a una escritura) espera ese cálculo (3,6 s); es el residuo documentado.

## No cubierto
Alta de centro (sin UI), atención de novedad con evaluación de infraestructura, combustible «consumo» por itinerario, edición de fichas (centro, módulo, ambiente, bien), paginación con más de 50 hechos, anulación/reactivación por la UI (se hizo por API).

## Residuo en la base (centro 118)
Anulado: incidente `EV-7967…`, novedad `EV-FD8D…`, bien `118-A01-CA01` y `-CA03`, `-EX01`, mantenimientos, fotos, intervención, servicio `SRV-118-LUZ`, vehículo `118-V01`, itinerario, combustible, tipo `zz-e2e-tipo-de-prueba`.
**Vigente (bloqueado por la regla 2)**: módulo `118-M01`, ambiente `118-A01`, bien `118-A01-CA02`, baja `EV-1840…`, reposición `EV-0E7D…`. Además, los precios y períodos no tienen reversión: `PUT /precios/zz-e2e-tipo-de-prueba` (tipo anulado) y el período 2026/1 de `SRV-118-LUZ` (servicio anulado).
