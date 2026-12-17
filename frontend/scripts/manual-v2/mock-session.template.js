async page => {
  const fixtures = __FIXTURES__;
  const blocked = [];
  const mocked = [];
  const changed = Object.fromEntries(Object.entries(fixtures).map(([k,v]) => {
    const copy = JSON.parse(JSON.stringify(v));
    return [k, Array.isArray(copy) ? copy : [copy]];
  }));
  const send = (route, data, status = 200, cors = false) => route.fulfill({
    status,
    contentType: 'application/json; charset=utf-8',
    headers: cors ? {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Headers': '*',
      'Access-Control-Allow-Methods': 'GET,POST,PUT,OPTIONS'
    } : undefined,
    body: JSON.stringify(cors ? data : { data })
  });
  const rows = name => changed[name] || [];
  const carOfBien = bien => {
    const ambiente = rows('ambientes').find(a => a.id === bien.ambienteId);
    return ambiente && ambiente.carId;
  };
  const carOfVehicle = id => rows('vehiculos').find(v => v.id === id)?.carId;
  const hasCar = (record, center) => !center || record.carId === center;
  const parseBody = request => { try { return request.postDataJSON() || {}; } catch { return {}; } };
  const appendOrMerge = (name, record, id) => {
    const list = rows(name);
    const index = list.findIndex(item => item.id === id || item.id === record.id);
    if (index >= 0) { list[index] = { ...list[index], ...record, id }; return list[index]; }
    const saved = { ...record, id };
    list.unshift(saved);
    return saved;
  };
  const generatedId = (prefix, count) => prefix + '-' + String(count + 1).padStart(3, '0');
  await page.context().unroute('**/*');
  await page.context().route('**/*', async route => {
    const request = route.request();
    const rawUrl = request.url();
    const pathMatch = /^[a-z]+:\/\/[^/]+([^?#]*)/i.exec(rawUrl);
    const path = pathMatch ? pathMatch[1] : '/';
    const queryString = rawUrl.split('?')[1]?.split('#')[0] || '';
    const param = key => {
      const match = queryString.match(new RegExp('(?:^|&)' + key + '=([^&]*)'));
      return match ? decodeURIComponent(match[1].replace(/\+/g, ' ')) : null;
    };
    const method = request.method();
    if (path.endsWith('/SPermiso')) {
      if (method === 'OPTIONS') return route.fulfill({ status: 204, headers: {
        'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': '*'
      } });
      const action = param('action');
      if (action === 'login') return send(route, {
        idUsuario: 999, idPerfil: 1, nombreUsuario: 'demo',
        nombresApellidos: 'Usuario de demostración', unidadOrganica: 'USPNNA',
        idPersonal: 999, perNroDocumento: '00000000'
      }, 200, true);
      if (action === 'itemsMenu2') return send(route, [{
        descripcion: 'SIGREC', orden: 1, subitems: [
          { descripcion: 'INICIO', enlace: '#', orden: 1, subitems: [] },
          { descripcion: 'Gestión de centros', enlace: 'centros', orden: 2, subitems: [] },
          { descripcion: 'Incidencias, bajas y reposiciones', enlace: 'incidencias', orden: 3, subitems: [] },
          { descripcion: 'Necesidades y presupuesto', enlace: '', orden: 4, subitems: [
            { descripcion: 'Necesidades', enlace: 'necesidades', orden: 1, subitems: [] },
            { descripcion: 'Inventario para planificación', enlace: 'necesidades/inventario', orden: 2, subitems: [] }
          ] },
          { descripcion: 'Servicios básicos y pagos', enlace: 'servicios', orden: 5, subitems: [] },
          { descripcion: 'Movilidad', enlace: '', orden: 6, subitems: [
            { descripcion: 'Vehículos', enlace: 'movilidad/vehiculos', orden: 1, subitems: [] },
            { descripcion: 'Itinerarios', enlace: 'movilidad/itinerarios', orden: 2, subitems: [] },
            { descripcion: 'Combustible', enlace: 'movilidad/combustible', orden: 3, subitems: [] }
          ] },
          { descripcion: 'Manual de usuario', enlace: 'manual', orden: 7, subitems: [] }
        ]
      }], 200, true);
      blocked.push(rawUrl);
      return send(route, { message: 'Ruta SRH no simulada.' }, 501, true);
    }
    const marker = path.indexOf('/api/v1/');
    if (marker >= 0) {
      const apiPath = path.slice(marker + '/api/v1'.length) || '/';
      const center = param('centro');
      mocked.push({ method, path: apiPath });
      const body = parseBody(request);
      if (method === 'OPTIONS') return route.fulfill({ status: 204 });
      if (apiPath === '/catalogos' && method === 'GET') return send(route, []);
      if (apiPath === '/catalogos/tipos-bien' && method === 'GET') return send(route, rows('tipos-bien'));
      if (apiPath === '/precios' && method === 'GET') return send(route, rows('tipos-bien').map(t => ({
        tipoId: t.id, precio: t.precio, fechaPrecio: t.fechaPrecio, procedencia: t.procedencia, historial: []
      })));
      if (apiPath.startsWith('/centros/unidades-organicas/') && method === 'GET') {
        return send(route, { id: 73, nombre: 'Unidad Orgánica de demostración' });
      }
      if (apiPath === '/centros/jerarquia' && method === 'GET') {
        return send(route, {
          cars: rows('cars').filter(c => !center || c.id === center),
          modulos: rows('modulos').filter(m => !center || m.carId === center),
          ambientes: rows('ambientes').filter(a => !center || a.carId === center),
          elementos: rows('elementos').filter(e => !center || e.carId === center)
        });
      }
      if (apiPath === '/bienes/datos' && method === 'GET') {
        return send(route, {
          bienes: rows('bienes').filter(b => !center || carOfBien(b) === center),
          eventos: rows('eventos').filter(e => !center || e.carId === center || rows('ambientes').some(a => a.id === e.ambienteId && a.carId === center)),
          inventarioPrevio: rows('inventario-previo').filter(r => !center || r.carId === center)
        });
      }
      if (apiPath === '/servicios' && method === 'GET') return send(route, rows('servicios').filter(s => hasCar(s, center)));
      if (apiPath === '/vehiculos' && method === 'GET') return send(route, rows('vehiculos').filter(v => hasCar(v, center)));
      if (apiPath === '/itinerarios' && method === 'GET') return send(route, rows('itinerarios').filter(i => !center || carOfVehicle(i.vehiculoId) === center));
      if (apiPath === '/combustible' && method === 'GET') return send(route, rows('combustible').filter(c => !center || carOfVehicle(c.vehiculoId) === center));
      if (apiPath === '/fotos' && method === 'GET') return send(route, rows('fotos').filter(f => hasCar(f, center)));
      if (apiPath === '/intervenciones' && method === 'GET') return send(route, rows('intervenciones').filter(i => !center || rows('ambientes').some(a => a.id === i.ambienteId && a.carId === center)));
      if (apiPath === '/mantenimientos' && method === 'GET') return send(route, rows('mantenimientos').filter(m => !center || m.carId === center || carOfVehicle(m.vehiculoId) === center));
      if (apiPath === '/inicio/resumen' && method === 'GET') {
        const cars = rows('cars');
        return send(route, {
          filas: cars.map(car => ({
            car: { id: car.id, nombre: car.nombre, inmueble: { condicion: car.inmueble?.condicion || null } },
            necesidades: { cantidad: 3, importeConocido: 1450, sinValorar: 1, infraestructura: 1, atendidas: 1 },
            estadoGeneral: 'atencion', ambientesCriticos: 1, modulosCriticos: 0, elementosCriticosInmueble: 1,
            elementosCriticos: 2, novedadesAbiertas: 1, bienesActivos: rows('bienes').filter(b => carOfBien(b) === car.id).length,
            bienesMalos: 2, registrosActivos: rows('bienes').filter(b => carOfBien(b) === car.id).length,
            verificados: 3, controles: { vencidos: 1, porVencer: 1, extintoresFaltantes: 1 }, fumigacion: '2026-11-20',
            vehiculos: { total: rows('vehiculos').filter(v => v.carId === car.id).length, operativos: 1, requierenMantenimiento: 0, detenidos: 0, sinInformar: 0, requierenAtencion: 0, presupuestoEstimado: 0, sinEstimar: 0 },
            servicios: { pendientes: 1, interrupciones: 0, sinInfo: 0, renovaciones: 1, recurrentes: 0 }
          })),
          jerarquia: { centros: cars.length, modulos: rows('modulos').length, ambientes: rows('ambientes').length },
          recorridos: { total: rows('itinerarios').length, noComparables: 1 }, avisos: { ahora: [], proximos: [] }
        });
      }
      if (apiPath.startsWith('/incidencias/hechos') && method === 'GET') {
        const facts = rows('eventos').map((event, index) => {
          const ambiente = rows('ambientes').find(a => a.id === event.ambienteId);
          const car = rows('cars').find(c => c.id === (event.carId || ambiente?.carId)) || rows('cars')[0];
          const modulo = ambiente && rows('modulos').find(m => m.id === ambiente.moduloId);
          return {
            id: event.id, tipo: event.tipo, fecha: event.fecha, titulo: event.titulo || event.detalle || 'Registro de demostración',
            anulado: Boolean(event.anulacion), carId: car?.id || null, ambienteId: event.ambienteId || null,
            ubicacion: [car?.nombre, modulo?.nombre, ambiente?.nombre].filter(Boolean).join(' › '),
            bienIds: event.bienIds || [],
            necesidad: { clave: index % 4 ? 'pendiente' : 'evaluacion', tono: index % 4 ? 'da' : 'in', label: index % 4 ? 'Pendiente' : 'Infraestructura en evaluación' }
          };
        }).sort((a,b) => String(b.fecha).localeCompare(String(a.fecha)));
        const all = facts.slice();
        while (all.length < 62) {
          const base = facts[all.length % Math.max(facts.length, 1)];
          if (!base) break;
          const number = all.length + 1;
          all.push({ ...base, id: 'SIM-' + String(number).padStart(3, '0'), titulo: base.titulo + ' · muestra', fecha: '2026-10-' + String((number % 28) + 1).padStart(2, '0') });
        }
        const filtered = all.filter(f =>
          (param('inactivos') === 'true' || !f.anulado) &&
          (!center || f.carId === center) &&
          (!param('anio') || f.fecha?.startsWith(String(param('anio')))) &&
          (!param('mes') || f.fecha?.slice(5,7) === String(param('mes')).padStart(2,'0')) &&
          (!param('ambiente') || f.ambienteId === param('ambiente')) &&
          (!param('tipo') || f.tipo === param('tipo')) &&
          (!param('necesidad') || f.necesidad.clave === param('necesidad')) &&
          (!param('q') || (f.titulo + ' ' + f.ubicacion + ' ' + f.bienIds.join(' ')).toLowerCase().includes(param('q').toLowerCase())));
        const pageNo = Number(param('pagina') || 1);
        const size = Number(param('tamano') || 50);
        const totalPages = Math.max(1, Math.ceil(filtered.length / size));
        const currentPage = Math.min(Math.max(1, pageNo), totalPages);
        const requested = param('hecho');
        const requestedFact = requested && all.find(f => f.id === requested);
        const requestedIndex = requested && filtered.findIndex(f => f.id === requested);
        return send(route, {
          total: filtered.length, pagina: currentPage, tamano: size,
          filas: filtered.slice((currentPage - 1) * size, currentPage * size),
          hechoCarId: requestedFact?.carId || null, hechoAnulado: requestedFact?.anulado ?? null,
          paginaDelHecho: requestedIndex >= 0 ? Math.floor(requestedIndex / size) + 1 : null
        });
      }
      if (apiPath === '/busqueda' || apiPath.startsWith('/centros/buscar')) {
        const q = (param('q') || '').toLowerCase();
        const items = [
          ...rows('cars').map(c => ({ tipo: 'centro', id: c.id, titulo: c.nombre, detalle: 'Centro de acogida residencial', carId: c.id })),
          ...rows('modulos').map(m => ({ tipo: 'modulo', id: m.id, titulo: m.nombre, detalle: 'Módulo', carId: m.carId })),
          ...rows('ambientes').map(a => ({ tipo: 'ambiente', id: a.id, titulo: a.nombre, detalle: 'Ambiente', carId: a.carId })),
          ...rows('bienes').map(b => ({ tipo: 'bien', id: b.id, titulo: b.nombre, detalle: b.codigoPatrimonial || '', carId: carOfBien(b) })),
          ...rows('vehiculos').map(v => ({ tipo: 'vehiculo', id: v.id, titulo: v.placa, detalle: v.tipo, carId: v.carId })),
          ...rows('servicios').map(s => ({ tipo: 'servicio', id: s.id, titulo: s.proveedor || s.tipo, detalle: s.tipo, carId: s.carId, extra: s.tipo }))
        ].filter(item => !q || (item.id + ' ' + item.titulo + ' ' + item.detalle).toLowerCase().includes(q)).slice(0, 20);
        return send(route, { items });
      }
      if (method !== 'GET') {
        const parts = apiPath.split('/').filter(Boolean).map(decodeURIComponent);
        const collection = parts[0];
        const targetId = parts.length > 1 ? parts[1] : null;
        let record;
        if (collection === 'centros' || collection === 'modulos' || collection === 'ambientes') {
          const list = collection === 'centros' ? 'cars' : collection;
          const prefix = collection === 'centros' ? 'CAR' : collection === 'modulos' ? 'MOD' : 'AMB';
          const existing = targetId ? rows(list).find(item => item.id === targetId) : null;
          const candidate = { ...(existing || {}), ...body };
          const id = targetId || candidate.id || generatedId(prefix, rows(list).length);
          record = appendOrMerge(list, candidate, id);
          return send(route, { registro: record, elementos: [] });
        }
        if (collection === 'bienes' || collection === 'tipos-bien') {
          const list = collection === 'bienes' ? 'bienes' : 'tipos-bien';
          const id = targetId || body.id || generatedId(collection === 'bienes' ? 'BIEN' : 'TIPO', rows(list).length);
          record = appendOrMerge(list, body, id);
          return send(route, record);
        }
        if (collection === 'precios') {
          const typeId = targetId;
          const type = rows('tipos-bien').find(item => item.id === typeId) || { id: typeId };
          Object.assign(type, body);
          return send(route, type);
        }
        if (collection === 'servicios') {
          const existing = targetId && rows('servicios').find(item => item.id === targetId);
          const candidate = body.datos ? { ...body.datos, carId: body.carId || existing?.carId, tipo: body.tipo || existing?.tipo, periodicidad: body.periodicidad || existing?.periodicidad } : body;
          if (parts.includes('periodos')) {
            const type = existing || {};
            type.periodos = type.periodos || {};
            type.periodos[parts[2]] = type.periodos[parts[2]] || { pagos: {}, pagados: [], pendientes: [] };
            return send(route, Object.assign(type, candidate));
          }
          if (parts.includes('hechos')) {
            const type = existing || {};
            type.hechos = type.hechos || [];
            const event = { ...body, id: generatedId('HECHO-SRV', type.hechos.length) };
            type.hechos.unshift(event);
            return send(route, Object.assign(type, candidate));
          }
          const id = targetId || body.id || generatedId('SRV', rows('servicios').length);
          record = appendOrMerge('servicios', { ...(existing || {}), ...candidate, id, hechos: existing?.hechos || [], periodos: existing?.periodos || {} }, id);
          return send(route, record);
        }
        if (['vehiculos','itinerarios','combustible'].includes(collection)) {
          const existing = targetId && rows(collection).find(item => item.id === targetId);
          if (collection === 'itinerarios' && parts.includes('ejecucion')) {
            const record = appendOrMerge(collection, { ...existing, realizado: body }, targetId);
            return send(route, record);
          }
          const candidate = body.datos ? { ...body.datos, carId: body.carId || existing?.carId, vehiculoId: body.vehiculoId || existing?.vehiculoId } : body;
          const id = targetId || body.id || generatedId(collection === 'vehiculos' ? 'VEH' : collection === 'itinerarios' ? 'IT' : 'CB', rows(collection).length);
          record = appendOrMerge(collection, { ...(existing || {}), ...candidate, id }, id);
          return send(route, record);
        }
        if (collection === 'mantenimientos') {
          const id = targetId || generatedId('MAN', rows('mantenimientos').length);
          record = appendOrMerge('mantenimientos', { ...body, id }, id);
          return send(route, { vehiculo: null, registros: [record] });
        }
        if (collection === 'incidencias') {
          const id = targetId || generatedId('EV', rows('eventos').length);
          record = appendOrMerge('eventos', { ...body, id, fecha: body.fecha || '2026-12-17' }, id);
          return send(route, record);
        }
        if (collection === 'fotos' || collection === 'intervenciones') {
          const id = targetId || generatedId(collection === 'fotos' ? 'FOT' : 'INT', rows(collection).length);
          record = appendOrMerge(collection, { ...body, id }, id);
          return send(route, record);
        }
        const id = targetId || generatedId('DEMO', 1);
        return send(route, { ...body, id });
      }
      blocked.push(rawUrl);
      return send(route, { message: 'Endpoint API sin simulación.' }, 501);
    }
    if (rawUrl.startsWith('https://fonts.googleapis.com/') ||
        rawUrl.startsWith('https://fonts.gstatic.com/') ||
        rawUrl.startsWith('https://srvapp02.inabif.gob.pe/intranet/Img/LOGO_INABIF_2020.png')) return route.continue();
    if (rawUrl.startsWith('http://10.101.0.36:9000/')) return route.continue();
    blocked.push(rawUrl);
    return route.abort('blockedbyclient');
  });
  const token = 'e30.eyJpZFVzdWFyaW8iOjk5OSwiaWRTaXN0ZW1hIjozNDV9.demo';
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.goto('http://10.101.0.36:9000/sigrec/?p=' + token + '#/inicio', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(2200);
  return { url: page.url(), blocked, mocked: mocked.slice(-8), ready: await page.locator('main').innerText() };
}
