export const CHAPTERS = [
  {
    id: 'start', title: 'Inicio y navegación', route: 'inicio',
    topics: ['inicio', 'indicadores', 'avisos', 'filtros', 'buscador', 'ayuda', 'menú', 'navegación'],
    cues: [
      { text: 'Inicio resume la situación de los centros y facilita llegar al detalle que requiere atención.' },
      { text: 'Las tarjetas reúnen jerarquía, necesidades, importe conocido, controles preventivos, bienes, verificaciones, vehículos y recorridos.' },
      { text: 'El importe conocido es parcial: SIGREC separa las necesidades sin precio y las de infraestructura que requieren evaluación.', action: async (page, ui) => ui.focus(page.getByText(/El importe conocido de/).first(), 'Presupuesto parcial') },
      { text: 'En Atención requerida, las pestañas muestran los avisos actuales y los próximos sesenta días; los filtros acotan tema y centro.', action: async (page, ui) => ui.scrollTo(page.getByText('ATENCIÓN REQUERIDA')) },
      { text: 'En Situación por centro, selecciona una cifra o un enlace para abrir el registro que la sustenta.', action: async (page, ui) => ui.scrollTo(page.getByText('SITUACIÓN POR CENTRO')) },
      { text: 'Inicio muestra el ámbito y el año de revisión; las pantallas de consulta permiten acotar sus listas con filtros propios.', action: async (page, ui) => ui.focus(page.getByText(/Ámbito:/).first(), 'Ámbito y año de revisión') },
      { text: 'La búsqueda global espera mientras escribes y acepta desde dos caracteres; elige un resultado para abrir su ficha.', action: async (page, ui) => { await ui.click(page.getByRole('button', { name: /Buscar/ }), 'Buscar en SIGREC'); const input = page.getByRole('textbox', { name: 'Buscar en SIGREC' }); await ui.fill(input, 'Camarote', 'Buscar un bien'); await page.waitForTimeout(700); } },
      { text: 'Desde el menú lateral abre Manual de usuario para buscar un video por pantalla o por función; la ayuda contextual abre el tema actual.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.focus(page.getByText('Manual de usuario', { exact: true }).first(), 'Manual de usuario'); } },
      { text: 'Si llegas desde un enlace interno, Volver regresa a la pantalla de origen conservando su contexto.', action: async (page, ui) => ui.focus(page.getByText('Necesidades y presupuesto').first(), 'Menú de SIGREC') }
    ]
  },
  {
    id: 'centers', title: 'Gestión de centros', route: 'centros',
    topics: ['centro', 'módulo', 'ambiente', 'bien', 'componente', 'inmueble', 'ficha', 'inventario', 'registrar', 'editar', 'anular', 'reactivar', 'trasladar', 'asociar', 'verificar', 'incidencia', 'fotografía', 'infraestructura', 'mantenimiento'],
    cues: [
      { text: 'Gestión de centros reúne las fichas y las operaciones de toda la jerarquía institucional.' },
      { text: 'El árbol se organiza como Centro, Módulo, Ambiente, Bien y Componente; un componente es un bien asociado a otro.', action: async (page, ui) => ui.click(page.locator('[data-nodo-id="car:AMA"]'), 'Centro') },
      { text: 'Selecciona un módulo para consultar su capacidad, tipo, pisos, área, condición y ubicación.', action: async (page, ui) => ui.click(page.locator('[data-nodo-id="mod:AMA-M01"]'), 'Módulo') },
      { text: 'Dentro del módulo, selecciona un ambiente para ver su ficha, infraestructura, bienes e historial.', action: async (page, ui) => ui.click(page.locator('[data-nodo-id="amb:AMA-D1"]'), 'Ambiente') },
      { text: 'Actualizar ficha del centro edita nombre y dirección, datos del inmueble, construcción, litigios y elementos de infraestructura.', action: async (page, ui) => { await ui.click(page.locator('[data-nodo-id="car:AMA"]'), 'Volver al centro'); await ui.click(page.getByRole('button', { name: /Actualizar ficha/ }), 'Actualizar ficha'); await page.waitForTimeout(350); } },
      { text: 'El dictado se habilita en una conexión segura; en esta sesión escribimos los datos directamente en los campos.', action: async (page, ui) => ui.focus(page.getByRole('textbox', { name: 'Nombre del centro' }), 'Escribir en el campo') },
      { text: 'Para registrar un módulo, completa nombre, tipo, capacidad, pisos, área, condición y referencia de ubicación.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.click(page.getByRole('button', { name: /Registrar módulo/ }), 'Registrar módulo'); await page.waitForTimeout(350); } },
      { text: 'El ambiente se registra desde su módulo con nombre, bloque, piso, área, puertas, ventanas y último pintado.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.click(page.locator('[data-nodo-id="mod:AMA-M01"]'), 'Seleccionar módulo'); await ui.click(page.getByRole('button', { name: /Registrar ambiente/ }), 'Registrar ambiente'); await page.waitForTimeout(350); } },
      { text: 'Registra el bien desde el ambiente: tipo, nombre, cantidad, rótulo, descripción, condición, adquisición, costo y vida útil.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.click(page.locator('[data-nodo-id="amb:AMA-D1"]'), 'Seleccionar ambiente'); await ui.click(page.getByRole('button', { name: /Registrar bien/ }), 'Registrar bien'); await page.waitForTimeout(500); } },
      { text: 'Un componente se registra asociado a un bien principal y puede incluir una posición, como cama superior o inferior.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.click(page.locator('[data-nodo-id="AMA-D1-C01"]'), 'Bien principal'); } },
      { text: 'Desde la ficha del bien puedes editar sus datos, verificarlo físicamente, informar deterioro, trasladarlo o asociar y separar componentes.' },
      { text: 'Registrar incidente, baja o reposición conserva los bienes afectados y sus antecedentes; las bajas son lógicas, no eliminaciones definitivas.', action: async (page, ui) => { await ui.click(page.locator('[data-nodo-id="amb:AMA-D1"]'), 'Ficha del ambiente'); await ui.click(page.getByRole('tab', { name: 'Incidencias' }), 'Incidencias'); await ui.focus(page.getByRole('button', { name: /Registrar incidente/ }), 'Registrar incidente'); } },
      { text: 'Las pestañas Fotografías y Seguridad y mantenimiento reúnen imágenes, novedades, intervenciones, controles preventivos y mantenimientos.', action: async (page, ui) => { await ui.click(page.locator('[data-nodo-id="car:AMA"]'), 'Ficha del centro'); await ui.click(page.getByRole('tab', { name: 'Fotografías' }), 'Fotografías'); await ui.focus(page.getByRole('button', { name: /Incorporar fotografía/ }), 'Incorporar fotografía'); } },
      { text: 'Mostrar inactivos permite consultar antecedentes; reactivar respeta las dependencias entre centro, módulo, ambiente y bien.', action: async (page, ui) => { await ui.click(page.getByRole('tab', { name: 'Seguridad y mantenimiento' }), 'Seguridad y mantenimiento'); } }
    ]
  },
  {
    id: 'incidents', title: 'Incidencias, bajas y reposiciones', route: 'incidencias',
    topics: ['incidencias', 'hechos', 'daño', 'robo', 'incendio', 'baja', 'reposición', 'verificación', 'paginación', 'buscar', 'filtrar'],
    cues: [
      { text: 'Esta pantalla consulta incidentes, bajas, reposiciones y otros hechos registrados en SIGREC.' },
      { text: 'Usa los filtros de ambiente, recurso, tipo de hecho y estado de necesidad; el ambiente requiere un centro seleccionado.', action: async (page, ui) => ui.focus(page.getByRole('combobox', { name: 'Hecho' }), 'Filtrar por hecho') },
      { text: 'La búsqueda encuentra un bien por nombre, rótulo o ubicación y conserva los demás filtros.', action: async (page, ui) => { const q = page.getByRole('textbox', { name: 'Recurso (bien, rótulo o ambiente)' }); await ui.fill(q, 'colchón', 'Buscar recurso'); await page.waitForTimeout(700); } },
      { text: 'Limpiar filtros restablece la consulta; Mostrar inactivos agrega los hechos anulados al resultado.', action: async (page, ui) => { await page.getByRole('button', { name: /Limpiar filtros/ }).click(); await ui.focus(page.getByRole('switch', { name: 'Mostrar inactivos' }), 'Mostrar inactivos'); } },
      { text: 'La lista llega ordenada desde el servidor y se divide en páginas de hasta cincuenta hechos.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.click(page.locator('.q-pagination button').nth(3), 'Página siguiente'); } },
      { text: 'Vuelve a la primera página y abre un hecho para revisar fecha, ubicación, recursos afectados, necesidad e historial.', action: async (page, ui) => { const pages = page.locator('.q-pagination button'); if (await pages.count() > 2) await ui.click(pages.nth(1), 'Volver a la primera página'); const row = page.getByRole('row').filter({ hasText: 'Baja por estructura quebrada' }).first(); await ui.click(row.getByRole('button').first(), 'Abrir detalle'); await page.waitForTimeout(1200); } },
      { text: 'La ficha relacionada se abre desde Gestión de centros; Volver conserva el hecho y la pantalla de origen.', action: async (page, ui) => ui.focus(page.getByRole('heading', { name: 'Recursos afectados' }), 'Bienes afectados') },
      { text: 'Para registrar o corregir un incidente, usa la acción de la ficha del centro, ambiente o bien correspondiente.' },
      { text: 'Reactivar o anular deja trazabilidad y valida primero las dependencias del registro.' }
    ]
  },
  {
    id: 'budget', title: 'Necesidades y presupuesto', route: 'necesidades',
    topics: ['necesidades', 'presupuesto', 'filtros', 'renovación', 'reposición', 'infraestructura', 'precios', 'catálogo', 'simulador', 'exportar'],
    cues: [
      { text: 'Necesidades consolida renovaciones, reposiciones e infraestructura que requiere evaluación.' },
      { text: 'Filtra por sección, año de revisión, tipo de bien y clasificación principal para acotar el análisis.', action: async (page, ui) => ui.focus(page.getByRole('combobox', { name: 'Clasificación principal' }), 'Clasificación principal') },
      { text: 'Cada centro abre el detalle que sustenta sus cifras; los antecedentes insuficientes se muestran aparte.' },
      { text: 'Exportar CSV descarga la consulta visible con sus filtros.', action: async (page, ui) => ui.click(page.getByRole('button', { name: 'Exportar CSV', exact: true }).first(), 'Exportar la consulta') },
      { text: 'Tipos de bien y precios abre el catálogo para buscar, filtrar, registrar tipos y consultar valores referenciales.', action: async (page, ui) => ui.click(page.getByRole('button', { name: /Tipos de bien y precios/ }), 'Abrir catálogo') },
      { text: 'El catálogo permite mostrar inactivos y recorrer sus páginas; cada precio conserva fecha y procedencia.', action: async (page, ui) => { const search = page.getByRole('textbox', { name: 'Buscar tipo de bien' }); await ui.fill(search, 'Silla de estudio', 'Buscar tipo'); await page.waitForTimeout(500); } },
      { text: 'Valorar un tipo registra el precio referencial y su fuente; sin precio, el costo permanece desconocido.', action: async (page, ui) => { await page.keyboard.press('Escape'); const valor = page.getByRole('button', { name: /Valorar Silla de estudio/ }); if (await valor.count()) await ui.click(valor, 'Valorar tipo de bien'); } },
      { text: 'El simulador explora escenarios de priorización; sus reglas son provisionales y no aprueban compras.', action: async (page, ui) => { await page.keyboard.press('Escape'); const sim = page.getByText('Simulador de presupuesto').first(); if (await sim.count()) await ui.scrollTo(sim); } },
      { text: 'Las necesidades atendidas por reposición y las de infraestructura tienen estados y enlaces propios para revisar su origen.' },
      { text: 'Una estimación conocida no equivale al presupuesto total: distingue siempre lo valorado, lo pendiente y lo que falta evaluar.' }
    ]
  },
  {
    id: 'inventory', title: 'Inventario para planificación', route: 'necesidades/inventario?car=AMA',
    topics: ['inventario', 'tipo de bien', 'equipo', 'detalle', 'condición', 'verificación', 'controles', 'exportar', 'QR', 'bien malo'],
    cues: [
      { text: 'Inventario presenta cantidades y condiciones para apoyar la planificación por tipo de bien.' },
      { text: 'En Resumen puedes agrupar por tipo o categoría y elegir el año de revisión.', action: async (page, ui) => ui.focus(page.getByRole('combobox', { name: 'Agrupar por' }), 'Agrupar el resumen') },
      { text: 'Consulta por equipo compara centros, condición, mantenimiento, controles preventivos y necesidades.', action: async (page, ui) => ui.click(page.getByRole('tab', { name: /Consulta por equipo/ }), 'Consulta por equipo') },
      { text: 'Elige un tipo para ver dónde existe y dónde necesita atención.', action: async (page, ui) => ui.focus(page.getByRole('combobox', { name: 'Tipo de bien' }), 'Tipo de equipo') },
      { text: 'Detalle de bienes lista registros activos y permite filtrar por centro, verificación y control.', action: async (page, ui) => ui.click(page.getByRole('tab', { name: /Detalle de bienes/ }), 'Detalle de bienes') },
      { text: 'Cada fila muestra ubicación, cantidad, condición, deterioro y datos de verificación; Ver ficha abre el registro completo.', action: async (page, ui) => ui.focus(page.getByRole('combobox', { name: 'Verificación' }), 'Filtrar por verificación') },
      { text: 'Bienes en mal estado reúne unidades con condición mala o inservible para facilitar su revisión.', action: async (page, ui) => ui.click(page.getByRole('tab', { name: /Bienes en mal estado/ }), 'Bienes en mal estado') },
      { text: 'Cuando la consulta tiene resultados, Exportar CSV descarga la vista; Ver necesidades abre el detalle del tipo seleccionado.', action: async (page, ui) => { const exportar = page.getByRole('button', { name: /Exportar CSV/ }); if (await exportar.isEnabled()) await ui.click(exportar, 'Exportar inventario'); else await ui.focus(exportar, 'Exportación disponible con resultados'); } },
      { text: 'La verificación por recorrido marca los bienes observados; el lector QR requiere cámara y conexión segura.' },
      { text: 'Si no están disponibles, escribe el rótulo o usa un lector USB.' }
    ]
  },
  {
    id: 'services', title: 'Servicios básicos y pagos', route: 'servicios?car=AMA&servicio=SRV-AMA-LUZ',
    topics: ['servicios', 'electricidad', 'agua', 'pago', 'pagar', 'período', 'proveedor', 'suministro', 'interrupción', 'restablecimiento', 'anular'],
    cues: [
      { text: 'Servicios básicos reúne el calendario de pagos y las fichas de suministro del centro elegido.' },
      { text: 'El calendario separa pagado, pendiente, sin información y períodos por venir; el año se controla desde los filtros de cabecera.', action: async (page, ui) => ui.scrollTo(page.getByText('PERÍODOS DE PAGO')) },
      { text: 'Registrar servicio solicita tipo, periodicidad, proveedor, teléfono y contacto, suministro o contrato, fechas y observaciones.', action: async (page, ui) => ui.click(page.getByRole('button', { name: /Registrar servicio/ }), 'Registrar servicio') },
      { text: 'El proveedor es obligatorio; los campos de inicio y renovación se dejan vacíos si no se conocen o no aplican.', action: async (page, ui) => ui.focus(page.getByRole('textbox', { name: /Proveedor/ }), 'Proveedor del servicio') },
      { text: 'Actualizar la ficha corrige proveedor y contrato; interrupciones y restablecimientos registran fecha y detalle.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.click(page.getByRole('button', { name: /Informar interrupción/ }), 'Informar interrupción'); } },
      { text: 'Al corregir un período pagado revisa fecha, importe y sustento; para un pendiente puedes informar vencimiento, motivo y detalle.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.click(page.getByRole('button', { name: /Luz, Ene: Pagado/ }), 'Consultar período pagado'); await ui.click(page.getByRole('button', { name: /Actualizar pago/ }), 'Actualizar pago'); await ui.focus(page.getByRole('textbox', { name: 'Sustento *' }), 'Sustento del pago'); } },
      { text: 'El historial conserva cuándo se interrumpió el servicio y cuándo fue restablecido.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.focus(page.getByRole('button', { name: /Informar restablecimiento/ }), 'Informar restablecimiento'); } },
      { text: 'Mostrar inactivos permite consultar fichas anuladas; las acciones de menú sirven para corregirlas o reactivarlas cuando proceda.', action: async (page, ui) => ui.focus(page.getByRole('switch', { name: 'Mostrar inactivos' }), 'Mostrar inactivos') },
      { text: 'Registrar el servicio y sus pagos documenta la situación; no equivale a aprobar un gasto.' }
    ]
  },
  {
    id: 'vehicles', title: 'Vehículos', route: 'movilidad/vehiculos?car=AMA&vehiculo=AMA-V01',
    topics: ['vehículo', 'placa', 'chofer', 'combustible', 'rendimiento', 'estado operativo', 'mantenimiento', 'anular', 'itinerario'],
    cues: [
      { text: 'Vehículos organiza las unidades por centro y muestra su estado operativo y datos de referencia.' },
      { text: 'Filtra por estado y muestra placa, chofer relacionado, combustible, rendimiento, itinerarios y acciones.', action: async (page, ui) => ui.focus(page.getByRole('combobox', { name: 'Estado operativo' }), 'Filtrar por estado') },
      { text: 'Registrar vehículo requiere centro, tipo, placa y combustible; chofer, rendimiento y estado se informan cuando se conocen.', action: async (page, ui) => ui.click(page.getByRole('button', { name: /Registrar vehículo/ }), 'Registrar vehículo') },
      { text: 'La ficha incluye conductor relacionado, estado y rendimiento de referencia; este valor es orientativo, no una norma.', action: async (page, ui) => ui.focus(page.getByRole('dialog').getByRole('combobox', { name: 'Estado operativo' }), 'Estado operativo') },
      { text: 'El menú de acciones permite actualizar la ficha, registrar mantenimiento y gestionar su estado.', action: async (page, ui) => { await page.keyboard.press('Escape'); const menu = page.locator('main button').filter({ hasText: 'more_vert' }).first(); await ui.click(menu, 'Acciones del vehículo'); } },
      { text: 'El mantenimiento registra fecha, próxima revisión, detalle e importe; también permite indicar si el vehículo queda operativo.', action: async (page, ui) => { await ui.click(page.getByText('Registrar mantenimiento', { exact: true }).last(), 'Registrar mantenimiento'); } },
      { text: 'Actualizar vehículo abre su ficha; los accesos a Itinerarios y Combustible conservan la unidad seleccionada.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.focus(page.getByRole('link', { name: /Itinerarios/ }).first(), 'Ir a itinerarios'); } },
      { text: 'Mostrar inactivos permite revisar antecedentes; anular conserva el registro y reactivar valida dependencias.', action: async (page, ui) => ui.focus(page.getByRole('switch', { name: 'Mostrar inactivos' }), 'Mostrar inactivos') },
      { text: 'Los datos faltantes permanecen como no informados y no se reemplazan con estimaciones inventadas.' }
    ]
  },
  {
    id: 'itineraries', title: 'Itinerarios', route: 'movilidad/itinerarios?vehiculo=AMA-V01',
    topics: ['itinerario', 'recorrido', 'fecha', 'destinos', 'mapa', 'ejecución', 'distancia', 'combustible', 'comparación'],
    cues: [
      { text: 'Itinerarios registra los recorridos previstos y permite compararlos con su ejecución real.' },
      { text: 'Selecciona el vehículo; la ficha muestra placa, chofer, combustible y rendimiento de referencia.' },
      { text: 'Registrar itinerario solicita fecha, propósito, destinos, horario y distancia prevista; la ruta puede ingresarse manualmente o definirse en el mapa.', action: async (page, ui) => ui.click(page.getByRole('button', { name: /Registrar itinerario/ }), 'Registrar itinerario') },
      { text: 'En la ficha del recorrido, previsto y realizado permanecen separados para distinguir planificación y ejecución.' },
      { text: 'Abre un recorrido pendiente y pulsa Informar ejecución para agregar salida, llegada y distancia real.', action: async (page, ui) => { await page.keyboard.press('Escape'); const row = page.getByRole('row').filter({ hasText: 'IT-0232' }); if (await row.count()) await ui.click(row.getByRole('button').first(), 'Abrir itinerario pendiente'); await ui.click(page.getByRole('button', { name: /Informar ejecución/ }).first(), 'Informar ejecución'); } },
      { text: 'Confirma los datos observados y guarda la ejecución; SIGREC actualiza los valores realizados del recorrido.', action: async (page, ui) => { const distance = page.getByRole('spinbutton', { name: 'Distancia (km)' }); await ui.fill(distance, '36', 'Distancia realizada'); await ui.click(page.getByRole('button', { name: 'Guardar', exact: true }), 'Guardar ejecución'); } },
      { text: 'Cuando existe ruta geográfica, Ver mapa muestra sus puntos; el ingreso manual sigue disponible si el mapa o la ubicación no están habilitados.' },
      { text: 'El registro de combustible asociado se abre desde el itinerario y evita declarar el mismo consumo más de una vez.', action: async (page, ui) => { await page.keyboard.press('Escape'); const consume = page.getByRole('button', { name: /Registrar consumo/ }).first(); if (await consume.count()) await ui.focus(consume, 'Registrar consumo del recorrido'); } },
      { text: 'La comparación estima litros a partir de distancia y rendimiento, y separa recorridos comparables de los que tienen datos incompletos.' },
      { text: 'El menú de cada recorrido permite consultar sus acciones; Mostrar inactivos conserva acceso a antecedentes anulados.' }
    ]
  },
  {
    id: 'fuel', title: 'Combustible', route: 'movilidad/combustible?vehiculo=AMA-V01',
    topics: ['combustible', 'carga', 'consumo', 'litros', 'sustento', 'itinerario', 'comparación', 'anular'],
    cues: [
      { text: 'Combustible separa lo cargado al vehículo del consumo declarado para un recorrido.' },
      { text: 'Elige el vehículo y revisa las tarjetas de litros cargados, consumos informados y recorridos comparables.' },
      { text: 'Informar combustible solicita fecha, cantidad y sustento; una carga se registra directamente al vehículo.', action: async (page, ui) => ui.click(page.getByRole('button', { name: /Informar combustible/ }), 'Informar combustible') },
      { text: 'Para declarar consumo, selecciona un itinerario ya ejecutado que todavía no tenga consumo informado.', action: async (page, ui) => ui.click(page.getByRole('radio', { name: /Consumo declarado/ }), 'Consumo declarado') },
      { text: 'Si no hay un recorrido elegible, SIGREC indica que primero debes informar su ejecución en Itinerarios.' },
      { text: 'Guarda el sustento junto con litros y fecha para mantener el antecedente de cada registro.', action: async (page, ui) => { const dialog = page.getByRole('dialog'); await ui.fill(dialog.getByRole('spinbutton', { name: 'Cantidad *' }), '4.2', 'Litros consumidos'); await ui.fill(dialog.getByRole('textbox', { name: 'Sustento (vale, declaración…)'}), 'Vale de prueba 008', 'Sustento del consumo'); const recorrido = dialog.getByRole('combobox', { name: 'Recorrido *' }); await recorrido.click(); const option = page.getByRole('option').filter({ hasText: 'IT-0232' }).first(); await option.click(); await ui.click(dialog.getByRole('button', { name: 'Registrar', exact: true }), 'Registrar consumo'); } },
      { text: 'La comparación usa distancia, rendimiento de referencia y consumo declarado; un resultado no comparable conserva esa limitación.', action: async (page, ui) => ui.scrollTo(page.getByText('COMPARACIÓN POR RECORRIDO')) },
      { text: 'El menú del registro permite actualizarlo, anularlo o reactivarlo según su estado.', action: async (page, ui) => { await page.keyboard.press('Escape'); const menu = page.getByRole('button', { name: /Acciones del registro/ }).first(); if (await menu.count()) await ui.click(menu, 'Acciones del registro'); } },
      { text: 'La carga ingresada al tanque no equivale al consumo realizado y se presenta como dato distinto.', action: async (page, ui) => { await page.keyboard.press('Escape'); await ui.focus(page.getByText('Carga al vehículo', { exact: true }).first(), 'Carga y consumo por separado'); } }
    ]
  },
  {
    id: 'manual', title: 'Manual de usuario', route: 'manual?chapter=start',
    topics: ['manual', 'capítulos', 'buscar', 'reproducir', 'subtítulos', 'enlace', 'descargar', 'ver todo', 'ayuda'],
    cues: [
      { text: 'El Manual de usuario reúne un video por pantalla, con índice y búsqueda por función.' },
      { text: 'Escribe una palabra como pagar o verificar y selecciona la pantalla que contiene la explicación.', action: async (page, ui) => { const search = page.getByRole('textbox', { name: 'Buscar una función' }); if (!await search.isVisible().catch(() => false)) await ui.click(page.getByRole('button', { name: /Índice de capítulos/ }), 'Abrir el índice'); await ui.fill(search, 'pagar', 'Buscar una función'); } },
      { text: 'Selecciona el capítulo para cargarlo; la reproducción comienza solo cuando pulsas Play.' },
      { text: 'Anterior y Siguiente recorren los videos; Ver todo inicia la reproducción consecutiva.', action: async (page, ui) => ui.focus(page.getByRole('button', { name: /Siguiente/ }), 'Cambiar de capítulo') },
      { text: 'Activa Subtítulos en el reproductor para seguir la narración; el nombre del capítulo aparece en cada subtítulo.' },
      { text: 'Copiar enlace comparte la pantalla y el instante actual; el parámetro de tiempo es opcional.', action: async (page, ui) => ui.click(page.getByRole('button', { name: /Copiar enlace/ }), 'Copiar enlace') },
      { text: 'Descargar capítulo guarda el video seleccionado con su pista de subtítulos.', action: async (page, ui) => ui.focus(page.getByRole('link', { name: /Descargar capítulo/ }), 'Descargar capítulo') },
      { text: 'El botón de ayuda en una pantalla funcional abre el capítulo relacionado y permite volver al contexto de origen.' },
      { text: 'Si un archivo no carga, Reintentar vuelve a solicitarlo; el índice sigue disponible para elegir otro capítulo.' },
      { text: 'En un teléfono, el índice queda debajo del reproductor y se despliega cuando necesitas cambiar de tema.', action: async (page, ui) => {
        const closeMenu = page.getByRole('button', { name: 'Cerrar menú' })
        if (await closeMenu.count() && await closeMenu.isVisible()) await closeMenu.click({ force: true })
        const url = 'http://10.101.0.36:9000/sigrec/#/manual?chapter=start'
        await page.evaluate(url => {
          document.body.style.background = '#d8e1ea'
          document.body.style.overflow = 'hidden'
          const app = document.querySelector('#q-app')
          if (app) app.style.display = 'none'
          const shell = document.createElement('div')
          shell.id = 'manual-mobile-preview-shell'
          Object.assign(shell.style, {
            position: 'fixed', left: '720px', top: '15px', width: '480px', height: '1050px',
            border: '8px solid #082f49', borderRadius: '28px', boxSizing: 'border-box',
            overflow: 'hidden', boxShadow: '0 18px 48px rgba(8, 47, 73, .35)', opacity: '0', transition: 'opacity 250ms ease'
          })
          const frame = document.createElement('iframe')
          frame.id = 'manual-mobile-preview'
          frame.title = 'Vista móvil del Manual de usuario'
          Object.assign(frame.style, { width: '100%', height: '100%', border: '0', display: 'block' })
          frame.src = url
          shell.appendChild(frame)
          document.body.appendChild(shell)
        }, url)
        const mobile = page.frameLocator('#manual-mobile-preview')
        await mobile.getByRole('button', { name: /Índice de capítulos/ }).click({ timeout: 5000 })
        await mobile.getByRole('textbox', { name: 'Buscar una función' }).fill('pagar')
        await mobile.locator('video').evaluate(video => video.readyState >= 1 || new Promise(resolve => video.addEventListener('loadedmetadata', () => resolve(true), { once: true })))
        await page.locator('#manual-mobile-preview-shell').evaluate(shell => { shell.style.opacity = '1' })
        await page.mouse.move(10, 1060)
        await page.waitForTimeout(5600)
      } }
    ]
  }
];
