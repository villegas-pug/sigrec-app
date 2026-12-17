# SPEC 057 — Clave pública del centro sin código

Complementa la SPEC 056. Donde difieran, prevalece esta.

## Problema

`SGR_CENTRO.CODIGO` es opcional (SPEC 056) pero el API lo usa como identificador público del centro (`carId`, `CentroResponse.id`).
Con `CODIGO` NULL, `GET /api/v1/inicio/resumen` (y el resto de colecciones) colapsaba todos los centros sin código en una clave `null`,
mezclaba sus módulos, ambientes, servicios y vehículos, y fallaba en las consultas por código. Los códigos generados de hijos
(`<codigo>-M01`, `-A01`, `-V01`, `SRV-…`) tampoco contemplaban un código nulo ni de 55 caracteres.

## Decisiones

- `Centro.clave()` = `CODIGO` si existe; si no, `#<id>` (p. ej. `#17`). `#` no cumple `[A-Z0-9]{1,55}`, así que nunca choca con un código real.
- La clave es el identificador público en el API y en la SPA (`carId`, `?centro=`, `?car=`, buscador de cabecera). El contrato JSON no cambia.
- `CentroRepositoryImpl` (`findByCodigo`, `bloquear`, `findByCodigoInOrderById`) resuelve `#id` por clave primaria.
- Las consultas de colecciones por ámbito (bienes, historial, inventario previo, bajas, incidentes, reposiciones, intervenciones, servicios, fotos,
  vehículos, mantenimientos) comparan contra `coalesce(c.codigo, concat('#', cast(c.id as string)))`; el buscador de centros y la unidad orgánica
  usan `COALESCE(c.CODIGO, '#' || TO_CHAR(c.ID))`.
- Al editar un centro se conserva su `CODIGO` real (nunca se guarda una clave derivada).
- Los códigos de módulos, ambientes y vehículos usan `ReglasJerarquia.prefijoHijo(centro, 33)`: el código del centro o `C<id>`, recortado a 33 caracteres
  para que el código completo quepa en 40. `SRV-` usa el mismo prefijo (sin recorte propio, ya se limita a 35).
- `FiltroConsulta`, `CentroController` y `MainLayout.vue` aceptan `[A-Z0-9]{1,55}` o `#\d{1,18}`; `AsignacionUsuario.centro` admite hasta 55 caracteres.

## Criterios de aceptación

1. Con dos centros sin código, `GET /api/v1/inicio/resumen` responde 200 y sus módulos, ambientes y avisos no se mezclan.
2. Un centro sin código se encuentra en el buscador de cabecera, se fija con `?car=#id` y sus pantallas cargan.
3. Un centro con código de 55 caracteres genera códigos de módulo, ambiente y vehículo de máximo 40 caracteres.
4. Editar un centro sin código lo deja con `CODIGO` NULL.

## Deuda

- «Código = identificador público» sigue acoplado; la salida estructural sería exponer siempre el id numérico (cambio de contrato).
- El alta de centros exige código en `CentroServiceImpl.crear` aunque la SPEC 056 lo declara opcional; queda fuera de esta SPEC.

## Validación

- Revisión estática y `git diff --check`; no ejecutar builds, pruebas ni servidores sin autorización.
