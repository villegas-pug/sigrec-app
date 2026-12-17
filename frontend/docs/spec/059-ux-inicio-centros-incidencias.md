# SPEC 059 — UX de Inicio, Gestión de centros e Incidencias

Continúa la [SPEC 058](058-optimizacion-carga-datos.md). Tras ella, las tres pantallas seguían lentas. Donde difieran, prevalece esta.

## Causas (confirmadas en el código)
- Cliente: `eventosRegistrados()` recreaba la lista en cada llamada y se invocaba por bien; `calcularNecesidades`, `reposicionDe`, `estadoDeBien`, `verificacionDe`, `revisionPendienteDe` y `novedadesDe` recorrían todos los eventos por bien, fila o ambiente (O(n×m)).
- Incidencias: tabla sin paginar, doble orden de la lista.
- Gestión de centros: espera a 8 grupos (29 000 bienes) antes de montar; `aplicarInventario` usaba `splice(0, n, ...29k)`.
- Inicio (backend): `Contexto.eventosRegistrados()` reconstruía la lista por bien; barridos completos de bienes por centro; traía el inventario previo sin usarlo.
- `InventarioConsultaImpl.hechos()` mapeaba todos los hechos y filtraba por periodo al final.

## Cambios
- Frontend: `eventosRegistrados` memoizado; índices `computed` (`reposicionVigenteDe`, `incidentesPorBien`, `verificacionesPorBien`, `bienesConRevisionPendiente`, `novedadesPorAmbiente`); `Set` de pendientes; `aplicarInventario` en bloques de 5000; Incidencias pagina de 50 en 50 (`pagina` se guarda con `useEstadoNavegacion`; elegir un hecho salta a su página).
- Carga progresiva (solo Gestión de centros, `meta.diferidos`): se monta con `jerarquia` y el resto llega en segundo plano (`cargandoSecundarios`, barra de progreso de cabecera). Los enlaces profundos (`?bien=`, `?ambiente=`, `?hecho=`, `?consulta=`…) siguen esperando a todo.
- Backend: `Contexto` con `eventosRegistrados`, `incidentesPorBien`, módulos/ambientes por centro y bienes activos por centro; `InventarioConsulta.consultarSinPrevios()` para Inicio; el periodo se aplica antes de mapear los hechos.

## Pendiente / riesgos
- Mientras llegan los datos secundarios, contadores y paneles de Gestión de centros muestran valores parciales (la barra de progreso lo indica).
- Árbol por demanda (`arbolDeCentros`), `Movilidad` y `ServiciosCalculo` no se tocaron.
- Medición de tiempos por pantalla y comparación JSON antes/después: pendientes de ejecutar.

## Validación hecha
- Backend: 37/37 pruebas (incl. `EquivalenciaInicioTest`).
