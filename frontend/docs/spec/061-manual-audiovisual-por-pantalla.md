# SPEC 061 — Manual audiovisual por pantalla

## Objetivo

Actualizar el manual integrado a partir del código vigente de SIGREC. La unidad de consulta y descarga será **una pantalla actual del menú por video**, no un capítulo que mezcle varias pantallas. El manual seguirá teniendo índice, búsqueda, enlaces directos y subtítulos.

La fuente funcional de verdad son `src/router/routes.js`, `src/config/menu.js`, las páginas y componentes que estas usan, y los servicios/endpoints actuales. Las specs, guiones y medios anteriores sirven como historial, no como evidencia de que una función siga implementada.

## Cobertura de pantallas

Habrá un video para cada ruta visible del menú, incluido el propio manual:

| Orden | Pantalla | Ruta | Alcance principal |
| --- | --- | --- | --- |
| 01 | Inicio | `inicio` | Resumen, avisos, navegación, filtros, buscador global y retorno al contexto |
| 02 | Gestión de centros | `centros` | Centro → Módulo → Ambiente → Bien → Componente; fichas, formularios, pestañas, fotos, infraestructura y acciones |
| 03 | Incidencias, bajas y reposiciones | `incidencias` | Búsqueda, filtros, páginas de hechos, detalle, afectados, historial y enlaces a registros relacionados |
| 04 | Necesidades | `necesidades` | Consultas, filtros, clasificación, valoración, catálogo, simulador y exportación |
| 05 | Inventario para planificación | `inventario` | Resúmenes, consultas, detalle, verificación, condición y exportaciones |
| 06 | Servicios básicos y pagos | `servicios` | Fichas, períodos, pagos, interrupciones, restablecimientos, historial y acciones |
| 07 | Vehículos | `vehiculos` | Fichas, estado, rendimiento, mantenimiento y enlaces a operaciones relacionadas |
| 08 | Itinerarios | `itinerarios` | Programación, ejecución, mapas, puntos, jornada y transiciones a combustible o vehículo |
| 09 | Combustible | `combustible` | Registros, litros, sustento, asociación a itinerario y comparación disponible |
| 10 | Manual de usuario | `manual` | Búsqueda de videos, selección, reproducción, subtítulos, enlaces, descarga y retorno a SIGREC |

Los diálogos, pestañas y formularios pertenecen al video de su pantalla anfitriona; no generan videos independientes. Los controles compartidos se demuestran donde aporten contexto y se explican una sola vez cuando repetirlos no añada información.

Las pantallas que ya no son rutas independientes no tendrán video propio: `locales`, `ambientes`, `bienes` y `bienes/registro` redirigen a Gestión de centros; `precios` lleva al catálogo dentro de Necesidades; `movilidad` redirige a Itinerarios; y `tablero` redirige a Inicio o a Inventario según la consulta. Las pantallas de error y acceso restringido se explican como estados de navegación, sin presentarlas como módulos del menú. SIGREC no incluye inicio de sesión propio.

## Cambios actuales a reflejar

- El buscador global consulta resultados en servidor, espera una pausa breve de escritura, limita los resultados al ámbito permitido y presenta estados de búsqueda y sin resultados. No descarga colecciones completas al abrirse.
- Gestión de centros carga primero la jerarquía y después los datos del centro seleccionado; sus cifras pueden ser parciales mientras se indica la carga. Los enlaces profundos mantienen su contexto.
- Incidencias muestra hechos paginados desde el servidor y carga el detalle y los datos del centro al seleccionarlo. Debe demostrarse el cambio de página y la conservación de filtros/contexto.
- Cambiar solo parámetros de navegación no debe presentarse como una recarga completa de los mismos datos.
- La jerarquía es Centro → Módulo → Ambiente → Bien → Componente. Un componente es un bien asociado a otro.

No se clasifican como funciones nuevas o eliminadas cambios que solo mejoran consultas internas. La matriz de cobertura debe distinguir acciones visibles de mejoras de rendimiento.

## Guion y narración

- Cada guion parte de los controles y estados implementados en la página y sus componentes actuales. Debe nombrar el propósito de la pantalla, los campos visibles que requieren decisión, las acciones disponibles, sus resultados y los caminos de salida.
- Mostrar al menos un flujo realista por acción principal y cubrir consultas, filtros, búsquedas, altas, actualización, anulación/reactivación, exportaciones y ayudas cuando existan en esa pantalla.
- Cada subtítulo WebVTT identifica el número y nombre de la pantalla y luego explica la acción. La locución acompaña la acción con pausas para leer formularios y resultados; no narra por adelantado cambios que aún no aparecen.
- La voz será en español latinoamericano, conversacional y pausada. El usuario eligió voz neural; se usará `es-PE-CamilaNeural` de Microsoft Edge TTS. Solo se enviarán los textos de locución, nunca registros, capturas ni respuestas de la aplicación. SAPI no se usará como voz final.
- Cámara, geolocalización y dictado solo se describen según el resultado comprobado. No se simulan permisos concedidos ni operaciones exitosas con hardware ausente.
- Se conserva una sola capa de subtítulos visible en el reproductor. Los MP4 descargables incluyen una pista seleccionable sincronizada.

## Producción y seguridad de datos

- El catálogo mantiene identificadores estables y relaciona cada pantalla con su ruta, temas de búsqueda, MP4, WebVTT, portada y duración medida. Se publican los medios actualizados en `public/manual/v2/`; `v1/` se conserva mientras se revisa y acepta `v2/`.
- Los enlaces guardados de los 14 temas actuales se resuelven con alias hacia el video de pantalla correspondiente, para no dejar enlaces rotos al consolidar contenidos.
- Se reutilizan el ensamblado, la sincronización de subtítulos, las portadas y la auditoría FFmpeg existentes. La matriz se genera con los medios finales, no con tiempos escritos de antemano.
- **No ejecutar los escenarios actuales sobre la API de desarrollo sin aislar sus datos.** Varios guiones crean, actualizan, anulan y reactivan registros con nombres de tutorial; la aplicación vigente persiste cambios por REST. La grabación requiere respuestas simuladas o una base local efímera y restablecible.
- El usuario autorizó Playwright CLI en su propia sesión para la captura (17-dic-2026), con respuestas de API simuladas y sin acceso a la API de desarrollo. Cada petición de red no simulada se bloqueará; las escrituras no alcanzarán la base real. No se usará Computer Use.
- Cada archivo se conserva en 1920×1080 o superior, H.264/AAC compatible y debajo de 100 MiB. El maestro completo, material crudo y herramientas locales quedan fuera del versionado.

## Validación y límites de ejecución

Contrastar pantalla por pantalla rutas, botones, formularios, campos, permisos, acciones y estados contra el código; revisar la matriz para que cada función visible tenga una demostración o una explicación contextual. Medir resolución, duración, tamaño, sincronización VTT/MP4, una sola pista visible y legibilidad de textos. Escuchar cada voz y revisar las transiciones con el video.

No ejecutar builds, servidores ni suites de pruebas. La generación autorizada de medios no implica autorización para alterar datos reales, hacer `commit`, `push` o publicar fuera del repositorio. La entrega final solo se considera completa cuando estén listos los diez videos, el catálogo, sus subtítulos y la matriz actualizada.
