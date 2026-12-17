package pe.gob.inabif.sigrec.inicio.calculo;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;
import pe.gob.inabif.sigrec.ambiente.dtos.AmbienteResponse;
import pe.gob.inabif.sigrec.bien.dtos.BienResponse;
import pe.gob.inabif.sigrec.centro.dtos.CentroResponse;
import pe.gob.inabif.sigrec.elemento.dtos.ElementoResponse;
import pe.gob.inabif.sigrec.inicio.dtos.InicioDatosResponse;
import pe.gob.inabif.sigrec.modulo.dtos.ModuloResponse;
import pe.gob.inabif.sigrec.vehiculo.dtos.VehiculoResponse;

/**
 * SPEC 044. Índices de solo lectura sobre las colecciones de Inicio. Equivale a {@code db} y a los helpers de
 * {@code frontend/src/services/datos.js}: una baja lógica (con sello de anulación) deja de contar.
 */
final class Contexto {
    final InicioDatosResponse datos;
    final LocalDate hoy;
    final List<String> elementosBase;

    final List<CentroResponse> carsVigentes;
    final Map<String, CentroResponse> carPorId = new HashMap<>();
    final Map<String, ModuloResponse> moduloPorId = new HashMap<>();
    final Map<String, AmbienteResponse> ambientePorId = new HashMap<>();
    final Map<String, BienResponse> bienPorId = new HashMap<>();
    final Map<String, VehiculoResponse> vehiculoPorId = new HashMap<>();
    final Map<String, BigDecimal> precioPorTipo = new HashMap<>();
    final List<Hecho> hechos;
    private final Set<String> bajas = new HashSet<>();
    private final Set<String> verificados = new HashSet<>();
    // SPEC 058: índices por clave para no recorrer todos los hechos y elementos por cada ambiente, módulo o centro.
    private final Map<String, List<Hecho>> novedadesPorAmbiente = new HashMap<>();
    private final Map<String, List<ElementoResponse>> elementosPorCar = new HashMap<>();
    private final Map<String, List<ElementoResponse>> elementosPorModulo = new HashMap<>();
    private final Map<String, List<ElementoResponse>> elementosPorAmbiente = new HashMap<>();
    // SPEC 059: se calculan una vez (antes cada llamada reconstruía la lista, y se llamaba una vez por bien).
    private final List<Hecho> eventosRegistrados;
    private final Map<String, List<Hecho>> incidentesPorBien = new HashMap<>();
    private final Map<String, List<ModuloResponse>> modulosPorCar = new HashMap<>();
    private final Map<String, List<AmbienteResponse>> ambientesPorCar = new HashMap<>();
    private final Map<String, List<BienResponse>> bienesActivosPorCar = new HashMap<>();
    // SPEC 060: reposición vigente por bien repuesto (la primera registrada).
    private final Map<String, Hecho> reposicionPorBien = new HashMap<>();

    Contexto(InicioDatosResponse datos, List<String> elementosBase, LocalDate hoy) {
        this.datos = datos;
        this.hoy = hoy;
        this.elementosBase = elementosBase;
        datos.jerarquia().cars().forEach(c -> carPorId.putIfAbsent(c.id(), c));
        datos.jerarquia().modulos().forEach(m -> moduloPorId.putIfAbsent(m.id(), m));
        datos.jerarquia().ambientes().forEach(a -> ambientePorId.putIfAbsent(a.id(), a));
        datos.inventario().bienes().forEach(b -> bienPorId.putIfAbsent(b.id(), b));
        datos.vehiculos().forEach(v -> vehiculoPorId.putIfAbsent(v.id(), v));
        // El importe usa el precio actual del tipo; sin precio no se valora (nunca se asume cero). Como en la SPA, el precio
        // solo se asocia a los tipos que existen en el catálogo de tipos de bien.
        var tipos = datos.tiposBien().stream().map(t -> t.id()).collect(Collectors.toSet());
        datos.precios().forEach(p -> {
            if (p.precio() != null && tipos.contains(p.tipoId())) precioPorTipo.putIfAbsent(p.tipoId(), p.precio());
        });
        carsVigentes = datos.jerarquia().cars().stream().filter(c -> c.anulacion() == null).toList();
        hechos = datos.inventario().eventos().stream().map(Hecho::desde).toList();
        for (var h : hechos) {
            if (h.novedad()) novedadesPorAmbiente.computeIfAbsent(h.ambienteId(), k -> new ArrayList<>()).add(h);
        }
        eventosRegistrados = hechos.stream().filter(h -> !h.novedad() && !h.cargaInicial()).toList();
        for (var e : eventosRegistrados) {
            if (!e.vigente() || !e.esIncidencia()) continue;
            for (var bienId : new java.util.LinkedHashSet<>(e.bienIds())) {
                if (e.requiereReposicion(bienId)) incidentesPorBien.computeIfAbsent(bienId, k -> new ArrayList<>()).add(e);
            }
        }
        for (var e : eventosRegistrados) {
            if ("reposicion".equals(e.tipo()) && e.vigente() && e.bienAnteriorId() != null) reposicionPorBien.putIfAbsent(e.bienAnteriorId(), e);
        }
        for (var m : datos.jerarquia().modulos()) {
            if (m.anulacion() == null) modulosPorCar.computeIfAbsent(m.carId(), k -> new ArrayList<>()).add(m);
        }
        for (var a : datos.jerarquia().ambientes()) {
            if (a.anulacion() == null) ambientesPorCar.computeIfAbsent(a.carId(), k -> new ArrayList<>()).add(a);
        }
        for (var e : datos.jerarquia().elementos()) {
            elementosPorCar.computeIfAbsent(e.carId(), k -> new ArrayList<>()).add(e);
            elementosPorModulo.computeIfAbsent(e.moduloId(), k -> new ArrayList<>()).add(e);
            elementosPorAmbiente.computeIfAbsent(e.ambienteId(), k -> new ArrayList<>()).add(e);
        }
        for (var h : hechos) {
            if (h.novedad() || !h.vigente()) continue;
            if ("baja".equals(h.tipo()) && !h.bienIds().isEmpty()) bajas.add(h.bienIds().get(0));
            if ("verificacion".equals(h.tipo())) verificados.addAll(h.bienIds());
        }
        // Bienes activos por centro, solo los de ambientes vigentes (como `ambientesDeCar`).
        for (var b : datos.inventario().bienes()) {
            if (!activo(b)) continue;
            var ambiente = ambientePorId.get(b.ambienteId());
            if (ambiente != null && ambiente.anulacion() == null) {
                bienesActivosPorCar.computeIfAbsent(ambiente.carId(), k -> new ArrayList<>()).add(b);
            }
        }
    }

    List<String> idsCarsVigentes() {
        return carsVigentes.stream().map(CentroResponse::id).toList();
    }

    /** El bien tiene una baja vigente (como {@code situacionDe(bien) === 'baja'} en la SPA, sin mirar su anulación). */
    boolean enBaja(String bienId) {
        return bajas.contains(bienId);
    }

    /** Reposición vigente que repuso al bien, o nulo. */
    Hecho reposicionDe(String bienId) {
        return reposicionPorBien.get(bienId);
    }

    /** Un bien está activo si no está anulado ni tiene una baja vigente. */
    boolean activo(BienResponse bien) {
        return bien.anulacion() == null && !bajas.contains(bien.id());
    }

    boolean verificado(BienResponse bien) {
        return verificados.contains(bien.id());
    }

    List<ModuloResponse> modulosDeCar(String carId) {
        return modulosPorCar.getOrDefault(carId, List.of());
    }

    List<AmbienteResponse> ambientesDeCar(String carId) {
        return ambientesPorCar.getOrDefault(carId, List.of());
    }

    /** Bienes activos de los ambientes vigentes de un centro. */
    List<BienResponse> bienesActivosDeCar(String carId) {
        return bienesActivosPorCar.getOrDefault(carId, List.of());
    }

    /** Eventos que no son novedades ni verificaciones de la carga inicial. */
    List<Hecho> eventosRegistrados() {
        return eventosRegistrados;
    }

    /** Incidentes vigentes que reportan necesidad para el bien, en orden de registro (sin filtrar por año). */
    List<Hecho> incidentesConNecesidad(String bienId) {
        return incidentesPorBien.getOrDefault(bienId, List.of());
    }

    List<Hecho> novedadesDe(String ambienteId) {
        return novedadesPorAmbiente.getOrDefault(ambienteId, List.of());
    }

    /** Elementos evaluados de un centro, un módulo o un ambiente (arco exclusivo: solo se usa uno de los tres). */
    List<ElementoResponse> elementosDe(String carId, String moduloId, String ambienteId) {
        var indice = carId != null ? elementosPorCar : moduloId != null ? elementosPorModulo : elementosPorAmbiente;
        return indice.getOrDefault(carId != null ? carId : moduloId != null ? moduloId : ambienteId, List.of());
    }

    /** Vehículos vigentes cuyo centro existe en la jerarquía (también si el centro está anulado). */
    List<VehiculoResponse> vehiculosEnAmbito() {
        return datos.vehiculos().stream().filter(v -> carPorId.containsKey(v.carId()) && v.anulacion() == null).toList();
    }

    /** {@code Centro › Módulo › Ambiente}; omite los niveles que no existen. */
    static String textoUbicacion(CentroResponse car, ModuloResponse modulo, AmbienteResponse ambiente) {
        var partes = new ArrayList<String>();
        if (car != null && car.nombre() != null && !car.nombre().isEmpty()) partes.add(car.nombre());
        if (modulo != null && modulo.nombre() != null && !modulo.nombre().isEmpty()) partes.add(modulo.nombre());
        if (ambiente != null && ambiente.nombre() != null && !ambiente.nombre().isEmpty()) partes.add(ambiente.nombre());
        return partes.stream().collect(Collectors.joining(" › "));
    }
}
