package pe.gob.inabif.sigrec.bien.service;

import lombok.RequiredArgsConstructor;
import pe.gob.inabif.sigrec.bien.dtos.BienResponse;
import pe.gob.inabif.sigrec.bien.dtos.InventarioResponse;
import pe.gob.inabif.sigrec.bien.mappers.BienResponseMapper;
import pe.gob.inabif.sigrec.bien.model.HistorialBien;
import pe.gob.inabif.sigrec.bien.repository.*;
import pe.gob.inabif.sigrec.centro.model.Centro;
import pe.gob.inabif.sigrec.centro.repository.CentroRepository;
import pe.gob.inabif.sigrec.incidencia.mappers.IncidenciaResponseMapper;
import pe.gob.inabif.sigrec.incidencia.model.*;
import pe.gob.inabif.sigrec.incidencia.repository.*;
import pe.gob.inabif.sigrec.security.Acceso;
import pe.gob.inabif.sigrec.shared.model.FiltroConsulta;
import pe.gob.inabif.sigrec.shared.model.HechoAuditable;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class InventarioConsultaImpl implements InventarioConsulta {
    private static final Set<String> RUTAS = Set.of("centros", "incidencias", "inventario", "necesidades", "inicio");
    private final BienRepository bienes;
    private final InventarioPrevioRepository previos;
    private final HistorialBienRepository historial;
    private final IncidenteRepository incidentes;
    private final AtencionRepository atenciones;
    private final BajaRepository bajas;
    private final ReposicionRepository reposiciones;
    private final BienImplicadoRepository implicados;
    private final CentroRepository centros;
    private final BienResponseMapper bienesMapper;
    private final IncidenciaResponseMapper hechosMapper;
    private final Acceso acceso;

    @Override
    public InventarioResponse consultar(FiltroConsulta filtro, Registro registro) {
        return consultar(filtro, registro, true);
    }

    @Override
    public InventarioResponse consultar(FiltroConsulta filtro, Registro registro, boolean incluirPrevios) {
        // SPEC 052: el periodo acota los hechos (Incidencias) o los bienes con su inventario previo (Necesidades,
        // Inventario); en ese caso llegan los hechos de esos bienes, que son su historia.
        if (filtro.porPeriodo() && registro == null) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Indique a qué registro se aplica el periodo.");
        }
        var periodoBienes = registro == Registro.BIEN ? filtro : FiltroConsulta.TODO;
        var periodoHechos = registro == Registro.HECHO ? filtro : FiltroConsulta.TODO;
        // CENTRO llega ya traducido en centros (FiltroCentros); aquí no se recibe.
        var grants = acceso.concesiones().stream().filter(a -> !"VEHICULO".equals(a.alcance())
                && a.rutas().stream().anyMatch(RUTAS::contains)).toList();
        if (grants.isEmpty()) throw new AccessDeniedException("Consulta de inventario no autorizada.");
        var ids = grants.stream().anyMatch(Acceso.Asignacion::global)
                ? centros.findAllByOrderById().stream().map(Centro::codigo).toList()
                : grants.stream().map(a -> a.centro().codigo()).distinct().toList();
        // Un centro fuera del ámbito deja la consulta vacía.
        ids = ids.stream().filter(filtro::deCentro).toList();
        if (ids.isEmpty()) return new InventarioResponse(List.of(), List.of(), List.of());
        var activos = bienes.findByAmbienteModuloCentroCodigoInOrderById(ids).stream()
                .filter(b -> periodoBienes.incluye(b.fechaRegistro())).map(bienesMapper::toResponse).toList();
        var anteriores = !incluirPrevios ? List.<pe.gob.inabif.sigrec.bien.dtos.InventarioPrevioResponse>of() : previos.findByCentroCodigoInOrderById(ids).stream()
                .filter(p -> periodoBienes.incluye(p.fechaRegistro())).map(bienesMapper::toResponse).toList();
        var eventos = hechos(ids, periodoHechos);
        if (periodoBienes.porPeriodo()) {
            // Con el periodo sobre los bienes, solo la historia de los bienes devueltos: un hecho que nombra un bien
            // registrado fuera del periodo referenciaría un bien que la respuesta no trae.
            var devueltos = activos.stream().map(BienResponse::id).collect(Collectors.toSet());
            eventos = eventos.stream().filter(e -> devueltos.containsAll(bienesDe(e))).toList();
        }
        return new InventarioResponse(activos, anteriores, eventos);
    }

    /** Bienes que nombra un hecho: afectados, trasladados y componentes. */
    private static Set<Object> bienesDe(Map<String,Object> hecho) {
        var referidos = new HashSet<Object>();
        if (hecho.get("bienIds") instanceof Collection<?> c) referidos.addAll(c);
        if (hecho.get("trasladados") instanceof Collection<?> c) referidos.addAll(c);
        if (hecho.get("componentes") instanceof Collection<?> c) {
            c.forEach(x -> { if (x instanceof Map<?,?> m && m.get("bienId") != null) referidos.add(m.get("bienId")); });
        }
        return referidos;
    }

    private List<Map<String,Object>> hechos(List<String> ids, FiltroConsulta filtro) {
        var ordenados = new ArrayList<Vista>();
        var historia = historial.findByBienAmbienteModuloCentroCodigoInOrderById(ids);
        var hijos = historia.stream().filter(h -> h.getTrasladoPrincipal() != null && h.vigente())
                .collect(Collectors.groupingBy(h -> h.getTrasladoPrincipal().id()));
        // SPEC 059: el periodo se aplica antes de mapear y de pedir implicados/atenciones, no sobre el resultado.
        historia.stream().filter(h -> h.getTrasladoPrincipal() == null && filtro.incluye(h.fechaRegistro()))
                .forEach(h -> ordenados.add(new Vista(h, hechosMapper.toResponse(h, hijos.getOrDefault(h.id(), List.of())))));
        // SPEC 058: implicados y atenciones se piden por lote (una consulta por cada 1000 hechos), no una por hecho.
        var listaIncidentes = incidentes.findByCentroCodigoInOrderById(ids).stream().filter(i -> filtro.incluye(i.fechaRegistro())).toList();
        var idsIncidentes = listaIncidentes.stream().map(Incidente::id).toList();
        var implicadosDeIncidente = porLotes(idsIncidentes, implicados::findByIncidenteIdInOrderById).stream()
                .collect(Collectors.groupingBy(v -> v.getIncidente().id()));
        var atencionesDeIncidente = porLotes(idsIncidentes, atenciones::findByIncidenteIdInOrderById).stream()
                .collect(Collectors.groupingBy(a -> a.getIncidente().id()));
        for (var i : listaIncidentes) {
            var afectados = vigentes(implicadosDeIncidente.getOrDefault(i.id(), List.of()));
            var atencion = atencionesDeIncidente.getOrDefault(i.id(), List.of()).stream().filter(Atencion::vigente).findFirst().orElse(null);
            ordenados.add(new Vista(i, hechosMapper.toResponse(i, afectados, atencion)));
        }
        var listaBajas = bajas.findByBienAmbienteModuloCentroCodigoInOrderById(ids).stream().filter(b -> filtro.incluye(b.fechaRegistro())).toList();
        var implicadosDeBaja = porLotes(listaBajas.stream().map(Baja::id).toList(), implicados::findByBajaIdInOrderById).stream()
                .collect(Collectors.groupingBy(v -> v.getBaja().id()));
        for (var b : listaBajas) {
            ordenados.add(new Vista(b, hechosMapper.toResponse(b, vigentes(implicadosDeBaja.getOrDefault(b.id(), List.of())))));
        }
        var listaReposiciones = reposiciones.findByBajaBienAmbienteModuloCentroCodigoInOrderById(ids).stream().filter(r -> filtro.incluye(r.fechaRegistro())).toList();
        var implicadosDeReposicion = porLotes(listaReposiciones.stream().map(Reposicion::id).toList(), implicados::findByReposicionIdInOrderById).stream()
                .collect(Collectors.groupingBy(v -> v.getReposicion().id()));
        for (var r : listaReposiciones) {
            ordenados.add(new Vista(r, hechosMapper.toResponse(r, vigentes(implicadosDeReposicion.getOrDefault(r.id(), List.of())))));
        }
        return ordenados.stream()
                .sorted(Comparator.comparing((Vista v) -> v.hecho().getOrdenImportacion(), Comparator.nullsLast(Integer::compareTo))
                        .thenComparing(v -> v.hecho().fechaRegistro()).thenComparing(v -> v.hecho().getCodigo()))
                .map(Vista::dto).toList();
    }

    /** Oracle admite como máximo 1000 elementos en un IN: las consultas por lote se parten en bloques. */
    private static final int LOTE = 900;

    private static <T> List<T> porLotes(List<Long> ids, java.util.function.Function<Collection<Long>, List<T>> consulta) {
        var resultado = new ArrayList<T>();
        for (int desde = 0; desde < ids.size(); desde += LOTE) {
            resultado.addAll(consulta.apply(ids.subList(desde, Math.min(desde + LOTE, ids.size()))));
        }
        return resultado;
    }

    private List<BienImplicado> vigentes(List<BienImplicado> filas) { return filas.stream().filter(BienImplicado::vigente).toList(); }
    private record Vista(HechoAuditable hecho, Map<String,Object> dto) {}
}
