from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'Informe_funcional_SIGREC_2026.pdf'
FONT = Path('C:/Windows/Fonts')
pdfmetrics.registerFont(TTFont('Arial', str(FONT / 'arial.ttf')))
pdfmetrics.registerFont(TTFont('Arial-Bold', str(FONT / 'arialbd.ttf')))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold', italic='Arial', boldItalic='Arial-Bold')
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyES', fontName='Arial', fontSize=10.2, leading=15, spaceAfter=9, textColor=colors.HexColor('#26334a')))
styles.add(ParagraphStyle(name='TitleES', fontName='Arial-Bold', fontSize=25, leading=31, textColor=colors.HexColor('#17375e'), spaceAfter=15))
styles.add(ParagraphStyle(name='H1ES', fontName='Arial-Bold', fontSize=17, leading=21, textColor=colors.HexColor('#17375e'), spaceBefore=12, spaceAfter=12, keepWithNext=True))
styles.add(ParagraphStyle(name='H2ES', fontName='Arial-Bold', fontSize=12.5, leading=17, textColor=colors.HexColor('#a91d2c'), spaceBefore=10, spaceAfter=7, keepWithNext=True))
styles.add(ParagraphStyle(name='SmallES', fontName='Arial', fontSize=8.3, leading=11, textColor=colors.HexColor('#536172'), spaceAfter=8))
styles.add(ParagraphStyle(name='CaptionES', parent=styles['SmallES'], alignment=TA_CENTER, spaceBefore=5, spaceAfter=11))
styles.add(ParagraphStyle(name='TableES', fontName='Arial', fontSize=8.2, leading=11, textColor=colors.HexColor('#26334a')))
styles.add(ParagraphStyle(name='WhiteES', fontName='Arial-Bold', fontSize=8.5, leading=11, textColor=colors.white))
story=[]
def p(s,style='BodyES'): story.append(Paragraph(escape(s), styles[style]))
def h(s): p(s,'H1ES')
def sub(s):
    p(s,'H2ES')
    benefits={'5.1 Inicio y situación por centro':'Permite identificar asuntos que requieren revisión y acceder a su contexto.','5.2 Gestión de centros: explorador y fichas':'Reúne ubicación y antecedentes para localizar recursos con mayor claridad.','5.3 Incidencias, bajas y reposiciones':'Facilita seguir los hechos y los recursos afectados.','5.4 Necesidades y presupuesto':'Ayuda a preparar información para la planificación.','5.5 Inventario para planificación':'Facilita consultar y revisar el estado de los bienes.','5.6 Servicios básicos y pagos':'Reúne los periodos y estados comunicados por centro.','5.7 Vehículos':'Concentra datos del parque vehicular y su atención.','5.8 Itinerarios':'Relaciona la planificación de recorridos con su ejecución.','5.9 Combustible':'Ayuda a relacionar movimientos de combustible y recorridos.','5.10 Manual de usuario':'Ofrece orientación desde la propia aplicación.'}
    if s in benefits:
        b=Table([[Paragraph('<b>BENEFICIO PARA EL USUARIO</b><br/>'+escape(benefits[s]),styles['TableES'])]],colWidths=[17*cm]); b.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#e7f2ee')),('LINEBEFORE',(0,0),(0,0),3,colors.HexColor('#23805e')),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)])); story.append(b);story.append(Spacer(1,8))
def br(): story.append(PageBreak())
def pic(name, caption):
    path=ROOT/'capturas'/name
    img=Image(str(path)); img._restrictSize(17.1*cm, 13.9*cm)
    story.append(KeepTogether([img, Paragraph(escape(caption),styles['CaptionES'])]))
def table(headers, rows, widths=None):
    body=[[Paragraph(escape(str(x)),styles['WhiteES']) for x in headers]]
    body += [[Paragraph(escape(str(x)),styles['TableES']) for x in row] for row in rows]
    t=Table(body,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#24466b')),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f5f8')]),('GRID',(0,0),(-1,-1),0.3,colors.HexColor('#cbd5df')),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    story.append(t); story.append(Spacer(1,10))

p('INABIF  |  USPNNA','H2ES')
story.append(Spacer(1,2.0*cm))
p('Informe funcional de actividades, implementación y resultados de SIGREC','TitleES')
p('Sistema Integrado de Gestión de Recursos de Centros','H2ES')
p('Periodo informado: 27 de octubre al 17 de diciembre de 2026','BodyES')
p('Versión preliminar para revisión: evidencia y cobertura pendientes','BodyES')
story.append(Spacer(1,1.5*cm))
p('Corte de observación: 17 de diciembre de 2026. Las cifras y capturas describen el entorno consultado y no sustituyen una conciliación con los sistemas de origen.','SmallES')
p('Responsable del servicio: una persona, pendiente de identificación formal en la documentación proporcionada.','SmallES')
br()
h('Contenido')
toc=TableOfContents(); toc.levelStyles=[ParagraphStyle(name='Indice',fontName='Arial',fontSize=10,leading=17,leftIndent=0,firstLineIndent=0)]
story.append(toc)
br()
h('1. Resumen ejecutivo')
p('SIGREC reúne información necesaria para conocer y gestionar los recursos de los centros de atención de la USPNNA. La solución organiza los establecimientos, sus módulos y ambientes, los bienes ubicados en ellos y los hechos que afectan su situación. También contempla necesidades, servicios básicos y movilidad, con una vista de resumen para orientar la atención de los responsables.')
p('El trabajo documentado muestra una evolución desde un prototipo funcional con datos de demostración hacia una aplicación integrada con la intranet y una fuente de datos institucional. El historial registra actividades de construcción de formularios, gestión de inventario, control de hechos, manual audiovisual, estructura de datos, integración y mejoras de navegación y consulta. Los antecedentes no permiten atribuir cada modificación individualmente a una persona sin contrastarla con los documentos del servicio.')
p('En la consulta del 17 de diciembre de 2026, el resumen de la aplicación mostraba 66 centros, 67 módulos, 1.662 ambientes y 28.899 bienes activos. Estas son cifras visibles del entorno de desarrollo en ese momento; no constituyen por sí mismas un conteo auditado de la migración desde SIGA, ni una medida de cobertura institucional definitiva.')
p('El informe combina observación directa, documentación funcional y antecedentes de validación. Los formularios se consultaron sin guardar cambios. La evidencia permite explicar funciones implementadas, pero no acredita por sí sola una conciliación de origen y destino, ni la ejecución exitosa actual de todas las acciones.')
table(['Dato observado','Alcance y lectura'],[['66 centros','Indicador de Inicio, ámbito Todos los CAR.'],['67 módulos y 1.662 ambientes','Indicador de Inicio en la misma consulta.'],['28.899 bienes','Denominador de bienes activos en Inicio; no equivale al total comprobado de registros migrados.'],['10 pantallas funcionales','Identificadas en el catálogo del proyecto; el perfil observado no mostró dos de ellas en el menú.']],[5.3*cm,11.7*cm])
br()
h('2. Contexto, objetivo y alcance')
p('Los centros necesitan conocer dónde se encuentran sus recursos, cuál es su condición y qué situaciones requieren atención. Esa información abarca datos heterogéneos: características del inmueble, ambientes, equipos y mobiliario, incidencias, necesidades de reposición, servicios y recursos de movilidad. Su consulta aislada dificulta seguir el contexto completo de una necesidad y relacionarla con el recurso afectado.')
p('El objetivo funcional de SIGREC es presentar esa información de manera organizada y facilitar su consulta y actualización desde el contexto de cada centro. La jerarquía permite pasar de una vista general a un ambiente y después a un bien específico, conservando referencias que ayudan a comprender su ubicación y antecedentes.')
p('La solución está orientada a responsables de la unidad, personal de centros y otros usuarios habilitados por la intranet. El menú depende del perfil institucional disponible. En la instancia observada se mostraron Inicio, Gestión de centros, Incidencias, Servicios, Movilidad y Manual; Necesidades e Inventario figuran en el catálogo del proyecto, pero no aparecieron en el menú de ese perfil.')
p('La herramienta ofrece información para gestionar y planificar. Una necesidad registrada no representa la aprobación de una compra, y la anotación de un pago de servicio no ejecuta una transferencia ni confirma automáticamente el restablecimiento del suministro.')
sub('Alcance y límites de la revisión')
p('El periodo de servicio empieza el 27 de octubre de 2026, según lo indicado para este informe. La documentación revisada contiene reuniones desde el 30 de octubre y el historial disponible registra cambios desde esa fecha hasta el 24 de noviembre; también existen especificaciones y evidencias posteriores. No se proporcionó orden de servicio, fecha de cierre contractual ni identificación formal del responsable.')
p('Se revisó una instancia ya iniciada y se abrieron formularios sin presentar ni guardar información. No se ejecutaron pruebas, compilaciones ni servidores durante esta elaboración, y no se hicieron consultas directas a la base de datos.')
br()
h('3. Actividades y evolución del trabajo')
table(['Periodo documentado','Actividad y evidencia'],[
['30 de octubre','Registro del prototipo inicial y reuniones de levantamiento con responsables. Se identificaron preguntas sobre fichas de centros, infraestructura, inventario y reportes.'],
['1 al 4 de noviembre','El historial registra formularios y edición de centros, bienes, servicios y vehículos; gestión de incidentes, bajas y reposiciones; navegación contextual, fotografías y dictado.'],
['9 al 11 de noviembre','Se documentan inventario de planificación, controles preventivos, retorno entre pantallas, jerarquía de módulos, elementos de infraestructura y manual integrado.'],
['19 al 24 de noviembre','El historial consigna diseño y consolidación de datos, integración con la aplicación, acceso por intranet, indicadores de inicio, unidades orgánicas y filtros por centro y periodo.'],
['16 de diciembre','Hay documentos de trabajo sobre la atención de tiempos de carga y una matriz histórica de validación en entorno de desarrollo; ambas requieren leerse con sus condiciones y limitaciones.'],
['17 de diciembre','Observación de la instancia y capturas para este informe, sin ejecutar registros ni modificar información.']],[4*cm,13*cm])
p('La cronología describe lo que consta en los materiales disponibles. No establece fechas para actividades sin evidencia ni implica que todas las funciones históricas hayan sido verificadas nuevamente en la versión desplegada.')
sub('Levantamiento y validación funcional')
p('Las reuniones y el cuestionario de trabajo registran la necesidad de revisar con las direcciones de los centros los campos, catálogos y criterios de evaluación. Entre las cuestiones figuraban la condición de infraestructura, los datos para planificar reposiciones, los servicios por centro, la situación de vehículos y los controles preventivos. Las preguntas formuladas no deben interpretarse automáticamente como decisiones institucionales aprobadas.')
sub('Diseño y organización de la información')
p('La evolución documentada incorpora un modelo que relaciona centro, módulo, ambiente y bien. Esta estructura da contexto a cada ficha y permite enlazar los sucesos que afectan a los recursos. La documentación también describe la incorporación de catálogos, información de mantenimiento, servicios y movilidad.')
sub('Integración y mejoras')
p('Se documenta el acceso desde la intranet y la consulta de datos por pantalla. Las mejoras posteriores se orientaron a hacer más ágil la entrada a Inicio, Gestión de centros e Incidencias ante un volumen mayor de información. Las mediciones existentes pertenecen a un entorno de desarrollo y no se presentan aquí como garantía de tiempos en producción.')
br()
h('4. Organización y navegación')
p('La aplicación se abre desde la intranet institucional y presenta una cabecera con la identidad del usuario, acceso al menú, búsqueda y avisos. En las pantallas que lo requieren aparecen filtros para entidad, línea de intervención, centro y año. La disponibilidad de pantallas depende del menú asignado al perfil.')
p('El usuario puede partir de un indicador o del explorador, abrir una ficha y seguir hacia registros relacionados. Las ayudas conducen al manual. El contexto mostrado en la ficha permite reconocer el centro, el módulo, el ambiente y, cuando corresponde, el bien seleccionado.')
pic('02-inicio.jpg','Figura 1. Vista de Inicio observada el 17/12/2026. Los indicadores representan la situación de la consulta y pueden cambiar.')
sub('Lectura de los indicadores')
p('El resumen presenta cantidades y señales de atención. Una cifra de cero debe interpretarse en función de los datos disponibles, del ámbito y de las reglas de la pantalla: no demuestra por sí sola que una necesidad o un riesgo no exista. Las situaciones sin información se deben completar o evaluar antes de extraer conclusiones.')
br()
h('5. Desarrollo funcional')
sub('5.1 Inicio y situación por centro')
p('Inicio proporciona una vista de conjunto para ubicar centros, bienes, necesidades, controles preventivos y movilidad. Su utilidad para la jefatura consiste en localizar áreas que requieren revisión y, cuando la pantalla ofrece un enlace, pasar del indicador al detalle que lo sustenta.')
p('La sección de atención requerida agrupa avisos por momento y permite aplicar filtros. La situación por centro reúne datos de infraestructura, novedades, bienes, controles, vehículos y servicios. La ausencia de avisos en una consulta no sustituye la revisión de información no registrada.')
sub('5.2 Gestión de centros: explorador y fichas')
p('La pantalla concentra la navegación de la jerarquía. En el panel de exploración el usuario identifica un centro y despliega sus módulos, ambientes y bienes; al seleccionar un elemento, la ficha muestra su información y las acciones disponibles. El filtro de situación permite ajustar la consulta de bienes activos y dados de baja.')
pic('10-centro-ficha.jpg','Figura 2. Ficha del centro CAR HOGAR SAN ANTONIO y explorador de recursos.')
p('La ficha del centro agrupa datos del establecimiento y del inmueble. Permite revisar dirección, condición y características registradas, además de pestañas de incidencias, fotografías, seguridad y mantenimiento, y módulos con sus ambientes. Los campos no informados o no evaluados conservan esa condición y no deben leerse como inexistencia de riesgo.')
p('En el caso observado, la ficha muestra el centro 116, un inmueble propio y estado general no constatable. El propio sistema señala que aún no se ha evaluado ningún elemento de infraestructura. Este dato ayuda a distinguir la disponibilidad de la ficha de la completitud de su evaluación.')
pic('11-centro-modulos.jpg','Figura 3. Relación del centro con el MÓDULO 1 y sus ambientes. Las cantidades corresponden a la consulta observada.')
sub('Módulos y ambientes')
p('El módulo agrupa espacios del centro y puede describirse mediante su nombre, tipo, ubicación, condición y características relevantes. Los ambientes representan los espacios donde se encuentran bienes o se identifican situaciones de infraestructura. La ficha y las acciones disponibles permiten mantener esa organización y consultar los elementos asociados.')
p('Los contadores del árbol indican registros relacionados con cada ambiente; el usuario puede desplegar uno para ubicar un bien concreto. La cifra visible debe interpretarse según el filtro y la carga de información de la consulta. El registro de un módulo o ambiente requiere completar el formulario y confirmar la operación; en esta revisión solo se documentó la consulta.')
pic('16-ambiente-ficha.jpg','Detalle del ambiente DIRECCIÓN: la ficha presenta ubicación, condición y datos de infraestructura; el árbol conserva el contexto del centro.')
pic('17-ambiente-recursos.jpg','Pestaña Recursos: muestra los bienes asociados al ambiente y permite abrir su ficha individual.')
sub('Bienes y componentes')
p('Cada bien cuenta con una ficha de identificación y contexto. Según la información disponible, puede presentar rótulo, código patrimonial, descripción, condición, ubicación, datos de adquisición, valor de referencia, mantenimiento y antecedentes. Un componente es un bien asociado a otro, relación que ayuda a revisar recursos vinculados sin perder su individualidad.')
pic('13-bien-ficha.jpg','Figura 4. Ficha de fotocopiadora en DIRECCIÓN, con ubicación, rótulo y código patrimonial visibles.')
p('La fotocopiadora observada tiene rótulo 2024-104343 y código patrimonial 742227260127. Su ficha muestra condición regular, estado activo y verificación pendiente. La vida útil figura pendiente de definir y el precio referencial no está informado: esas ausencias no equivalen a un costo de reposición de cero.')
p('Desde la ficha se ofrecen acciones para actualizar información, registrar una incidencia y acceder a otras operaciones. La disponibilidad de una acción no prueba que haya sido ejecutada; el resultado depende de los datos ingresados, las reglas y la confirmación del usuario.')
pic('14-bien-acciones.jpg','Figura 5. Acciones ofrecidas para el bien: verificación, traslado, baja y anulación.')
sub('Verificación, traslado, baja y reposición')
p('La verificación permite informar la fecha y si lo encontrado coincide con lo registrado, o si existen diferencias; también admite una observación. De este modo se documenta una revisión física del bien. La imagen muestra el formulario abierto, no una verificación guardada.')
pic('15-verificacion-formulario.jpg','Figura 6. Formulario de verificación física abierto sin guardar datos.')
p('El traslado sirve para reflejar un cambio de ubicación. La baja y la reposición permiten seguir el retiro de un bien y su eventual sustitución. La ficha observada informa que para registrar la reposición del bien nuevo primero debe registrarse la baja. Los componentes asociados requieren atención individual conforme a las reglas disponibles.')
sub('Infraestructura, fotografías y mantenimiento')
p('Las fichas agrupan información sobre infraestructura y controles preventivos. Las fotografías complementan la descripción del recurso o del estado observado, y los antecedentes ayudan a reconstruir las intervenciones informadas. El registro de mantenimiento, fumigación u otras actuaciones aporta continuidad a la gestión; su existencia en la interfaz no acredita que se haya realizado una actuación física.')
sub('5.3 Incidencias, bajas y reposiciones')
p('La consulta reúne hechos de distintos centros y ofrece filtros por recurso, ambiente, tipo de hecho, necesidad y situación. Desde la lista puede abrirse el detalle para reconocer ubicación, recursos afectados y antecedentes. La pantalla observada indica que las operaciones se realizan desde las fichas de Gestión de centros.')
pic('03-incidencias.jpg','Figura 7. Consulta de hechos. Algunos registros visibles corresponden a datos de prueba documentados en el entorno de desarrollo.')
p('La documentación histórica describe una secuencia en la que un incidente identifica una afectación, la baja refleja el retiro de un bien y la reposición registra un bien nuevo. Esas etapas responden a decisiones distintas: no todos los incidentes implican automáticamente una baja o reposición. Los registros de prueba visibles no deben presentarse como hechos operativos reales.')
sub('5.4 Necesidades y presupuesto')
p('La documentación funcional describe una consulta de necesidades de bienes e infraestructura, con clasificación, valoración y acceso a un catálogo de precios de referencia. El objetivo es reunir información que ayude a preparar la planificación y reconocer qué casos requieren mayor evaluación.')
p('La valorización depende de la disponibilidad de un precio de referencia. Cuando falta el precio, la necesidad debe tratarse como no valorada, no como gratuita. El simulador documentado permite explorar un monto disponible, pero no aprueba adquisiciones ni compromete presupuesto.')
p('Esta pantalla no figuró en el menú del perfil consultado. Su descripción se basa en la matriz funcional del proyecto y en una validación histórica con un perfil simulado; no se dispone de una captura actual directa para este informe.')
sub('5.5 Inventario para planificación')
p('El inventario para planificación permite, según la documentación del proyecto, consultar bienes por ámbito, tipo, condición y situación, revisar sus fichas y apoyar recorridos de verificación física. Las vistas de equipos y bienes en mal estado facilitan identificar grupos que necesitan atención o mayor información.')
p('La verificación puede incluir lectura de rótulos o ingreso manual cuando se encuentre disponible. Una captura del formulario individual observado se incluye en la figura 6. La pantalla completa de Inventario no estaba disponible en el menú del perfil consultado; por ello su funcionamiento actual no se considera comprobado mediante esta revisión.')
sub('5.6 Servicios básicos y pagos')
p('La pantalla agrupa servicios por centro y presenta periodos con estados como pagado, pendiente, sin información y por venir. La ficha puede reunir proveedor, datos de suministro, contrato, periodicidad y observaciones, de acuerdo con la documentación funcional.')
pic('04-servicios.jpg','Figura 8. Calendario de servicios sin centro seleccionado; los estados explican la lectura de los periodos.')
p('En la consulta observada se solicitaba seleccionar un centro para ver sus servicios y el calendario de pagos. Un periodo sin información no debe confundirse automáticamente con un pago pendiente. Informar una interrupción o su restablecimiento permite registrar el estado comunicado; informar un pago es una anotación de control, no una transacción bancaria.')
sub('5.7 Vehículos')
p('La pantalla de Vehículos ayuda a identificar el parque registrado por centro, su estado operativo, combustible, chofer relacionado, mantenimiento y rendimiento de referencia. Un resumen distingue vehículos operativos y los que requieren atención. En el ámbito consultado se mostraron cero vehículos vigentes; esto describe el estado del entorno observado, no la existencia física del parque institucional.')
pic('05-vehiculos.jpg','Figura 9. Vista de vehículos en el ámbito consultado, sin vehículos vigentes visibles.')
p('El formulario permite ingresar centro, tipo, placa, combustible y otros datos como chofer, estado y rendimiento cuando se conocen. El rendimiento es una referencia y debe interpretarse con sus condiciones. Abrir el formulario no crea un vehículo; se canceló sin guardar.')
pic('06-vehiculo-formulario.jpg','Figura 10. Formulario de vehículo abierto para revisión y cancelado sin registrar información.')
sub('5.8 Itinerarios')
p('Itinerarios está orientado a preparar y consultar recorridos de vehículos, diferenciar lo planificado de lo ejecutado y vincular la información con combustible. La documentación describe selección de vehículo, destino, fecha, puntos en mapa y distancia, con opciones manuales según disponibilidad.')
pic('07-itinerarios.jpg','Figura 11. Pantalla de itinerarios; el registro aparece deshabilitado porque no hay vehículos en el ámbito visible.')
p('En la instancia consultada no había vehículos en el ámbito y el botón de registro estaba deshabilitado. Por esta razón no se dispone de una demostración actual del mapa ni de un recorrido completado. Una validación histórica del prototipo informó un recorrido de ejemplo; ese antecedente no prueba la operación actual.')
sub('5.9 Combustible')
p('La pantalla está orientada a consultar cargas y consumos por vehículo y relacionarlos con itinerarios cuando corresponda. Una carga de combustible y un consumo son hechos diferentes; una comparación con rendimiento de referencia requiere datos suficientes y no constituye una medición oficial por sí sola.')
pic('08-combustible.jpg','Figura 12. Pantalla de combustible sin vehículos disponibles en el ámbito observado.')
p('En la consulta actual no se pudo abrir el registro porque no había vehículos disponibles. La descripción de los campos y acciones procede de la documentación funcional y no de un registro completado durante esta revisión.')
sub('5.10 Manual de usuario')
p('El manual integrado ofrece un índice de capítulos, búsqueda, reproducción, navegación entre contenidos, enlace directo y descarga del capítulo disponible. Ayuda al usuario a localizar una explicación sin abandonar el contexto de trabajo.')
pic('09-manual.jpg','Figura 13. Manual integrado con 14 capítulos de la versión disponible en la instancia.')
p('La instancia muestra 14 capítulos de la versión anterior. La documentación posterior plantea reorganizar el manual en diez videos por pantalla, pero esa actualización audiovisual figura pendiente y no debe presentarse como ya disponible.')
br()
h('6. Datos incorporados y caso de un centro')
sub('6.1 Información observada y procedencia')
p('La documentación de optimización describe una carga masiva y menciona, para una observación anterior, más de 66 centros, 1.661 ambientes y 28.898 bienes. En la consulta actual de Inicio se muestran 66 centros, 67 módulos, 1.662 ambientes y 28.899 bienes activos. Las diferencias pueden obedecer a fechas, filtros, cambios o criterios de conteo distintos; las fuentes consultadas no permiten determinar su causa.')
p('Se indicó que los datos migrados pueden consultarse en la aplicación. El sistema permite verificar que existen fichas, relaciones, rótulos y códigos patrimoniales, pero esta revisión no contó con el archivo o consulta de origen SIGA, bitácora de importación ni acta de conciliación. Por ello no es posible certificar cuántos registros proceden de SIGA, sus transformaciones, coincidencias, diferencias o controles efectivamente aplicados.')
p('Para completar la conciliación se necesita comparar, con una misma fecha de corte y criterios explícitos, los identificadores de origen y destino; revisar duplicados y registros sin relación; contrastar cantidades por centro y ambiente; y documentar las diferencias justificadas. Estas son verificaciones recomendadas, no controles que este informe afirme ya ejecutados.')
sub('6.2 CAR HOGAR SAN ANTONIO')
p('El caso siguiente muestra relaciones y cifras verificadas en la aplicación el 17 de diciembre de 2026. Sirve para orientar el cotejo con la fuente institucional, pero la procedencia individual desde SIGA y la conciliación con el origen no pudieron comprobarse en esta revisión.')
table(['Nivel','Identificación observada','Relación o cantidad'],[
['Centro','CAR HOGAR SAN ANTONIO · 116','1 módulo y 30 ambientes en su ficha.'],
['Módulo','MÓDULO 1 · 116-M1','Módulo de uso común con 30 ambientes.'],
['Ambiente','DIRECCIÓN · 116-M1-001','21 registros de bienes y 0 componentes.'],
['Bien','FOTOCOPIADORA EN GENERAL · 2024-104343','Código patrimonial 742227260127; condición regular.'],
['Bien','IMPRESORA LASER · 2024-104351','Ejemplo visible dentro de DIRECCIÓN.'],
['Bien','ESCRITORIO DE MADERA · 2024-104350','Ejemplo visible dentro de DIRECCIÓN.']],[2.5*cm,8.2*cm,6.3*cm])
p('Otras referencias de la misma consulta son ADMINISTRACIÓN (116-M1-002), con 34 registros de bienes, y COMEDOR (116-M1-004), con 16. La vista de Inicio muestra 723 bienes activos para este centro. El conteo de registros por ambiente y el indicador de bienes activos no deben sumarse o compararse sin confirmar que usan el mismo criterio.')
pic('12-centro-bienes.jpg','Figura 14. Exploración del módulo, sus ambientes y bienes asociados.')
sub('Esquema de la relación observada')
d = Drawing(485, 112)
nodes = [(0,'CENTRO','San Antonio','116'),(123,'MÓDULO','Módulo 1','116-M1'),(246,'AMBIENTE','Dirección','116-M1-001'),(369,'BIEN','Fotocopiadora','2024-104343')]
for x, title, name, code in nodes:
    d.add(Rect(x,32,108,68,rx=5,ry=5,fillColor=colors.HexColor('#edf2f8'),strokeColor=colors.HexColor('#24466b')))
    d.add(String(x+7,83,title,fontName='Arial-Bold',fontSize=8,fillColor=colors.HexColor('#a91d2c')))
    d.add(String(x+7,65,name,fontName='Arial-Bold',fontSize=8,fillColor=colors.HexColor('#17375e')))
    d.add(String(x+7,48,code,fontName='Arial',fontSize=8,fillColor=colors.HexColor('#26334a')))
for x in (108,231,354):
    d.add(Line(x,66,x+13,66,strokeColor=colors.HexColor('#24466b')))
    d.add(Polygon([x+13,66,x+9,69,x+9,63],fillColor=colors.HexColor('#24466b'),strokeColor=colors.HexColor('#24466b')))
story.append(d)
p('Relación observada en SIGREC. El código patrimonial de la fotocopiadora es 742227260127; la procedencia desde SIGA no se verificó.','SmallES')
table(['Centro','Módulo','Ambiente','Ejemplos de bienes'],[['CAR HOGAR SAN ANTONIO\n116','MÓDULO 1\n116-M1','DIRECCIÓN\n116-M1-001\n21 registros','Fotocopiadora 2024-104343\nImpresora 2024-104351\nEscritorio 2024-104350'],['Mismo centro','Mismo módulo','ADMINISTRACIÓN\n116-M1-002','34 registros de bienes'],['Mismo centro','Mismo módulo','COMEDOR\n116-M1-004','16 registros de bienes']],[4*cm,3.4*cm,4.3*cm,5.3*cm])
p('Para contrastar este caso con SIGA se recomienda buscar el centro y el código patrimonial de la fotocopiadora, verificar denominación y ubicación en la fuente, y registrar las posibles diferencias de codificación o traslado. Sin esa consulta no se afirma que los identificadores de SIGREC sean idénticos a los del sistema de origen.')
br()
h('6.3. Detalle documentado de la incorporación desde SIGA')
p('Una revisión adicional localizó los guiones de incorporación de centros, módulos, ambientes, tipos de bienes y bienes en el repositorio institucional de base de datos. Los textos describen la preparación y las reglas de carga; su existencia no demuestra, por sí sola, que cada instrucción se haya ejecutado ni que los resultados se hayan conciliado.')
table(['Etapa','Origen y destino funcional','Resultado previsto'],[
['1. Centros','Información de unidades orgánicas y registro de centros SIGREC.','Disponer de los centros de destino con los cuales relacionar la información posterior.'],
['2. Módulos','Centros activos existentes en SIGREC.','Crear un MÓDULO 1 de uso común por centro activo, incluso cuando no haya ambientes de origen vinculados.'],
['3. Ambientes','Ubicaciones físicas de SIGA vinculadas mediante un mapeo de centros.','Crear ambientes bajo el módulo correspondiente, conservando el código de ubicación como parte de la identificación.'],
['4. Tipos de bienes','Clasificaciones de los bienes patrimoniales seleccionados.','Preparar un catálogo de tipos para identificar y clasificar los bienes.'],
['5. Bienes','Patrimonio activo de SIGA asociado a ambientes comprendidos.','Registrar cada bien en su ambiente, con identificadores, denominación y condición disponibles.']],[2.4*cm,7.0*cm,7.6*cm])
sub('Alcance previsto y excepciones')
p('El guion de ambientes documenta 58 correspondencias entre centros de SIGREC y ubicaciones patrimoniales de SIGA, y ocho centros sin correspondencia en ese momento. Algunos emparejamientos quedaron señalados para revisión. Las cifras corresponden al mapeo documentado, no a una conciliación posterior.')
p('El guion de bienes prevé considerar bienes activos asociados a ambientes comprendidos en ese mapeo. Excluye bienes ubicados únicamente a nivel de centro, sin ubicación o en ubicaciones no relacionadas. La estimación de aproximadamente 28.898 bienes corresponde al volumen esperado en desarrollo y no acredita cuántos terminaron incorporados.')
sub('¿Por qué se observan 67 módulos para 66 centros?')
p('El diseño de la carga inicial prevé un módulo por cada centro activo. En la consulta de Inicio se observaron 67 módulos y 66 centros. La matriz histórica de pruebas registra además un módulo sintético de prueba que permanecía vigente en el centro 118; esto constituye una posible explicación de la diferencia, pero no se ha conciliado el desglose completo y no puede afirmarse que sea su causa definitiva. La aplicación permite registrar módulos adicionales.')
sub('Relación específica de San Antonio')
p('El guion de ambientes documenta para San Antonio una ubicación de origen 485 y el ambiente de Dirección con código 001. En el mapeo aparece la correspondencia del identificador interno 537 con la ubicación 485. La aplicación muestra el centro con código visible 116, módulo 116-M1 y ambiente 116-M1-001. Identificador interno y código visible son referencias distintas. Esta coincidencia es evidencia del diseño de la relación; aún falta cotejar el registro de SIGA y la ejecución efectiva.')
sub('Datos del bien y criterios de transformación')
table(['Información de SIGA','Tratamiento previsto en SIGREC','Alcance y cuidado'],[
['Código de activo','Código patrimonial del bien.','Sirve como referencia para el contraste individual con origen.'],
['Código de barras','Rótulo; si falta, se prevé usar el código de activo.','El rótulo y el código patrimonial pueden ser diferentes.'],
['Descripción y características','Nombre y descripción del bien.','El guion prevé limitar el texto y reportar posibles recortes.'],
['Fecha de ingreso o compra','Fecha de adquisición con precisión de mes.','Si no existe fecha, se mantiene sin informar.'],
['Estado de conservación','Condición equivalente según una tabla de correspondencia.','Valores no contemplados quedan sin condición, en lugar de inferirla.'],
['Clasificación patrimonial','Tipo de bien y categoría referencial.','La distinción mobiliario/equipo se documenta como heurística sujeta a revisión.'],
['Marca, modelo, serie y valores','No previstos en el guion examinado.','No deben presentarse como información migrada por ese procedimiento.']],[4.2*cm,6.0*cm,6.8*cm])
sub('Controles previstos y evidencia pendiente')
p('Los guiones incluyen consultas previas para identificar ambientes ausentes, tipos sin catalogar, rótulos duplicados, conflictos de identificadores y campos fuera de tamaño. También prevén informar valores de conservación no reconocidos, descripciones recortadas y fechas ausentes, además de evitar volver a insertar ciertos registros existentes. Son controles previstos en los guiones; no se encontraron sus resultados de ejecución ni un acta de aceptación.')
p('Para acreditar la migración completa se requiere conservar el resultado de esas verificaciones, contrastar los registros de origen y destino por centro y ambiente, documentar exclusiones y diferencias, y verificar el caso de San Antonio mediante su ubicación 485, ambiente 001 y código patrimonial del bien. No se han ejecutado estas consultas en este informe.')
br()
h('6.4. Guía de lectura de los procesos')
table(['Proceso','Secuencia de uso','Resultado que ayuda a obtener'],[
['Ubicar un bien','Elegir centro, abrir módulo, seleccionar ambiente y buscar el rótulo.','Conocer la ubicación y acceder a su ficha y antecedentes.'],
['Revisar infraestructura','Abrir la ficha del centro o ambiente y consultar sus elementos y condición.','Reconocer información evaluada y datos aún pendientes.'],
['Verificar un bien','Abrir la ficha, elegir informar verificación y consignar coincidencia o diferencias.','Dejar constancia de la revisión cuando se confirme el registro.'],
['Atender una incidencia','Consultar el hecho y abrir el recurso afectado; informar las acciones según corresponda.','Conservar el contexto de la afectación y su seguimiento.'],
['Preparar necesidades','Filtrar los bienes o necesidades y revisar los precios disponibles.','Consolidar información para planificar, sin aprobar una compra.'],
['Controlar servicios','Seleccionar un centro y revisar la ficha y los periodos de cada servicio.','Distinguir pagos informados, pendientes y periodos sin información.'],
['Gestionar movilidad','Revisar vehículos, planificar itinerarios e informar combustible con sustento.','Relacionar vehículo, recorrido y consumo cuando existan datos.']],[3.3*cm,7.1*cm,6.6*cm])
p('Las secuencias describen las capacidades documentadas. En esta revisión la operación de guardado no se ejecutó y algunos formularios no estuvieron accesibles por el perfil o por ausencia de vehículos vigentes.')
br()
h('7. Resultados, beneficios y estado')
sub('Resultados sustentados')
p('La instancia observada presenta una aplicación navegable con resumen, fichas jerárquicas, consulta de incidencias, servicios, movilidad y manual. La ficha del caso estudiado permite seguir la relación entre centro, módulo, ambiente y bien con sus identificadores y estado. La documentación del proyecto describe además las pantallas de Necesidades e Inventario para planificación.')
p('La integración de la interfaz con la intranet y una fuente de datos institucional está documentada y se observó una sesión activa con información de centros. Eso no acredita que todos los permisos, reglas o escenarios de persistencia hayan sido verificados en esta revisión.')
sub('Beneficios previstos para la gestión')
p('La organización jerárquica facilita localizar un recurso y comprender su contexto; las fichas y antecedentes favorecen la continuidad de la información; y las consultas consolidadas pueden apoyar la identificación de prioridades. La valoración de necesidades y los controles de servicios pueden respaldar la preparación de decisiones, siempre que los datos estén completos y actualizados.')
p('Estos beneficios expresan la utilidad esperada de las funciones. No se proporcionaron mediciones institucionales que permitan atribuir ahorros, reducciones de tiempo, mejoras de cobertura o resultados de gestión a SIGREC.')
sub('Antecedentes de validación')
p('Un informe del 11 de noviembre documenta recorridos en un prototipo con datos ficticios. Una matriz del 16 de diciembre describe pruebas históricas en desarrollo, con registros sintéticos y algunas pantallas mediante perfil simulado; también señala casos no cubiertos y registros de prueba que permanecían en el entorno. Ambos antecedentes se citan como resultados de sus respectivas condiciones, no como pruebas realizadas durante la presente revisión.')
p('Las especificaciones de diciembre documentan mejoras y tiempos observados en desarrollo. No se dispone aquí de una medición independiente y comparable de producción; por ello no se atribuyen porcentajes de mejora al servicio.')
br()
h('8. Evidencias, criterios y pendientes')
table(['Aspecto','Estado y acción pendiente'],[
['Periodo y autoría','Inicio indicado: 27/10/2026. Corte de trabajo: 17/12/2026. Falta documento contractual y nombre confirmado de la persona responsable.'],
['SIGA','La fuente de origen y una conciliación no estuvieron disponibles. Confirmar origen, cantidades, fecha, transformaciones, controles y diferencias.'],
['Necesidades e Inventario','No aparecieron en el menú del perfil observado. Revisar con un perfil autorizado y obtener capturas actuales.'],
['Movilidad','No había vehículos vigentes visibles; recorridos y combustible no pudieron demostrarse con datos actuales.'],
['Operaciones','Se abrieron formularios sin guardar. La persistencia y el resultado de cada acción no se validaron en esta revisión.'],
['Manual','Se observaron 14 capítulos existentes; la nueva cobertura de diez videos figura pendiente en la documentación.'],
['Datos de prueba','La matriz histórica identifica registros sintéticos en desarrollo. No deben interpretarse como hechos institucionales reales.']],[4.1*cm,12.9*cm])
sub('Matriz resumida de trazabilidad')
table(['Actividad o capacidad','Sustento disponible','Alcance de la evidencia'],[
['Levantamiento funcional','Reuniones y cuestionario de 30/10/2026.','Preguntas y necesidades documentadas; no todas son decisiones aprobadas.'],
['Fichas e inventario','Historial del proyecto, matriz funcional y capturas 2 a 6.','La consulta y formularios mostrados son actuales; no se guardaron cambios.'],
['Incidencias y servicios','Capturas 7 y 8 y matriz histórica.','La lista incluye datos de prueba; la validación histórica corresponde a su entorno.'],
['Movilidad y manual','Capturas 9 a 13 y documentación funcional.','Se muestran estados vacíos y un formulario sin guardar; manual visible de 14 capítulos.'],
['Datos y jerarquía','Inicio, ficha del centro y capturas 4 y 14.','Confirman datos visibles en SIGREC; no acreditan conciliación con SIGA.'],
['Mejoras de carga','Documentos de optimización de diciembre.','Mediciones reportadas en desarrollo, sin verificación independiente actual.']],[4.3*cm,5.2*cm,7.5*cm])
sub('Fuentes consultadas')
p('Aplicación SIGREC en la intranet, observada el 17/12/2026; historial del proyecto disponible; matriz de cobertura funcional del manual; especificaciones del prototipo, integración y optimización; índice de reuniones y cuestionario funcional; informe histórico de validación del 11/11/2026 y matriz histórica del 16/12/2026.')
p('La presente revisión no accedió a SIGA ni a una bitácora de migración y no efectuó consultas directas a Oracle. Las capturas muestran la sesión y el entorno de desarrollo disponibles al momento de la observación.')
p('Fuentes adicionales para la incorporación desde SIGA: guiones institucionales 003 de centros, 004 de módulos y ambientes, 005 de tipos de bien y 006 de bienes, ubicados en sigeif_ssi_inabif_plsql/plsql_scripts/sigrec/dml. Su lectura describe reglas y controles previstos; no certifica su ejecución.')
sub('Glosario')
table(['Término','Significado funcional'],[['Centro','Establecimiento o unidad registrada que agrupa sus recursos.'],['Módulo','Agrupación de ambientes dentro de un centro.'],['Ambiente','Espacio del módulo donde pueden ubicarse bienes.'],['Bien','Recurso identificado que puede tener ubicación, condición e historial.'],['Componente','Bien asociado a otro bien.'],['Necesidad','Requerimiento identificado para revisión o planificación; no es una compra aprobada.'],['Verificación','Información registrada sobre el resultado de una revisión física.'],['Rótulo','Identificador visible de un bien en SIGREC; no necesariamente coincide con su código patrimonial.']],[4*cm,13*cm])

def footer(c, doc):
    c.setStrokeColor(colors.HexColor('#c82233')); c.line(1.8*cm,1.55*cm,19.2*cm,1.55*cm)
    c.setFont('Arial',8); c.setFillColor(colors.HexColor('#687687'))
    c.drawString(1.8*cm,1.08*cm,'SIGREC | Informe funcional | Corte: 17/12/2026')
    c.drawRightString(19.2*cm,1.08*cm,str(doc.page))

class InformeDoc(SimpleDocTemplate):
    def afterFlowable(self,flowable):
        if isinstance(flowable,Paragraph) and flowable.style.name=='H1ES' and flowable.getPlainText()!='Contenido':
            self.notify('TOCEntry',(0,flowable.getPlainText(),self.page))
doc=InformeDoc(str(OUTPUT),pagesize=A4,rightMargin=1.8*cm,leftMargin=1.8*cm,topMargin=1.8*cm,bottomMargin=1.9*cm,title='Informe funcional de SIGREC',author='USPNNA - INABIF')
doc.multiBuild(story,onFirstPage=footer,onLaterPages=footer)
print(OUTPUT)
