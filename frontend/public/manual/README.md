# Manual audiovisual de SIGREC

## Edición vigente

El catálogo activo reproduce **10 videos independientes**, uno por cada pantalla actual del menú, incluido el Manual de usuario. Los archivos finales están en `v2/` como MP4 Full HD, subtítulos WebVTT y una portada por pantalla. El catálogo y las duraciones se generan desde los medios terminados.

La cobertura está en [`docs/manual-coverage.md`](../../docs/manual-coverage.md), la matriz de tiempos en [`docs/manual-demonstrations.md`](../../docs/manual-demonstrations.md) y las decisiones de alcance en [`SPEC 061`](../../docs/spec/061-manual-audiovisual-por-pantalla.md).

`v1/` conserva la edición anterior. El catálogo vigente apunta a `v2/`; los identificadores de capítulos previos se resuelven mediante alias hacia la pantalla actual correspondiente.

## Fuente funcional

Los guiones y la matriz se contrastan con las rutas, el menú, las páginas y sus componentes actuales. La jerarquía demostrada es Centro → Módulo → Ambiente → Bien → Componente. Las operaciones se narran como las implementa la interfaz: por ejemplo, informar un pago documenta la situación del período y no ejecuta una transacción bancaria.

La voz es neural en español latinoamericano (`es-PE-CamilaNeural`), ralentizada un 8 % para facilitar la comprensión. Los subtítulos muestran el número y el nombre de la pantalla junto a cada explicación. La aplicación presenta una sola pista de subtítulos y cada MP4 descargable incluye una pista seleccionable.

## Proceso reproducible

- `scripts/manual-v2/manual-narrate-v2.mjs [id...]` genera locución y tiempos SRT desde los guiones de pantalla.
- `scripts/manual-v2/manual-mock-session-v2.mjs` prepara una sesión Playwright CLI con respuestas de API simuladas; las rutas no simuladas quedan bloqueadas.
- `scripts/manual-v2/manual-record-v2.mjs [id...]` captura a 1920 × 1080 y sincroniza las acciones con el audio.
- `scripts/manual-v2/manual-finalize-v2.mjs` ensambla MP4 H.264/AAC, agrega subtítulos WebVTT y revisa resolución, pistas y tamaño.
- `scripts/manual-v2/manual-consolidate-v2.mjs` crea un MP4 maestro local en `artifacts/manual-usuario/v2/maestro/`, con subtítulos continuos y diez marcadores de capítulo. Conserva las pistas de video y audio, y deja 0,4 s después de cada narración.

Los guiones modifican únicamente los datos en memoria de la sesión simulada; no escriben en la API del entorno. Las grabaciones crudas, audios intermedios, registros, maestros completos y archivos temporales quedan en `frontend/artifacts/manual-usuario/`, excluidos de Git. El maestro v1 se conserva en su ubicación local; el nuevo maestro v2 no reemplaza los videos por pantalla. Los medios finales de `public/manual/v2/` sí se versionan junto a SIGREC.

La revisión no ejecutó builds, servidores ni suites de pruebas. El proceso usó la instancia ya disponible. No se creó un sitio aparte ni se publicó fuera del repositorio; los commits y el push siguen sujetos a autorización independiente.
