package pe.gob.inabif.sigrec.inicio.calculo;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.stream.Collectors;
import pe.gob.inabif.sigrec.shared.model.FiltroConsulta;

/**
 * SPEC 060. Lista de incidencias, bajas y reposiciones lista para consultar, con el estado de necesidad de cada hecho ya
 * calculado. Reproduce {@code hechosRegistrados}, {@code estadoNecesidad} y {@code estadoDeBien} de
 * {@code frontend/src/services/incidencias.js} (y el filtrado de {@code IncidenciasPage.vue}) sobre los mismos datos que
 * Inicio, de modo que la pantalla no necesita descargar el inventario completo. Es inmutable y se comparte entre usuarios.
 */
public final class IndiceHechos {
    /** Estado de necesidad de un hecho: {@code clave} para filtrar; {@code tono} y {@code label} para mostrarlo. */
    public record Necesidad(String clave, String tono, String label) {}

    public record Fila(String id, String tipo, String fecha, String titulo, boolean anulado, String carId,
                       String ambienteId, String ubicacion, List<String> bienIds, Necesidad necesidad) {}

    /** Parámetros de consulta; los nulos o vacíos no filtran. */
    public record Consulta(FiltroConsulta periodo, String ambienteId, String tipo, String necesidad, String texto,
                           boolean inactivos, int pagina, int tamano, String hechoId) {}

    /**
     * Sobre el hecho pedido ({@code hechoId}): {@code hechoCarId} es su centro (nulo si no existe), {@code hechoAnulado} si está
     * anulado y {@code paginaDelHecho} la página (base 1) donde queda con los filtros actuales (nulo si los filtros lo excluyen).
     */
    public record Pagina(long total, int pagina, int tamano, List<Fila> filas, String hechoCarId, Boolean hechoAnulado, Integer paginaDelHecho) {}

    private record Entrada(Fila fila, LocalDateTime registrado, String busqueda) {}

    private static final Necesidad ANULADO = new Necesidad("anulado", "ne", "Anulado");
    private static final Necesidad PENDIENTE = new Necesidad("pendiente", "da", "Pendiente");
    private static final Necesidad ATENDIDA = new Necesidad("atendida", "ok", "Atendida");
    private static final Necesidad SIN = new Necesidad("sin", "ne", "Sin necesidad reportada");
    private static final Necesidad SIN_ABIERTA = new Necesidad("sin", "ne", "Sin necesidad abierta");
    private static final Necesidad EVALUACION = new Necesidad("evaluacion", "in", "Infraestructura en evaluación");

    private static final Set<String> TIPOS_HECHO = new HashSet<>();
    static {
        TIPOS_HECHO.addAll(ReglasInicio.INCIDENTES);
        TIPOS_HECHO.addAll(ReglasInicio.TIPOS_NOVEDAD);
        TIPOS_HECHO.add("baja");
        TIPOS_HECHO.add("reposicion");
    }

    private final List<Entrada> entradas;

    private IndiceHechos(List<Entrada> entradas) {
        this.entradas = entradas;
    }

    /** @param anioRevision año de revisión de las necesidades (el siguiente al actual) */
    static IndiceHechos construir(Contexto ctx, int anioRevision) {
        var pendientes = NecesidadesCalculo.calcular(ctx, anioRevision, new ArrayList<>(ctx.carPorId.keySet())).pendientes()
                .stream().map(NecesidadesCalculo.Pendiente::id).collect(Collectors.toSet());
        // Mismo orden que la SPA: lista de eventos al revés y orden estable por fecha descendente.
        var hechos = new ArrayList<>(ctx.eventosRegistrados().stream().filter(h -> TIPOS_HECHO.contains(h.tipo())).toList());
        java.util.Collections.reverse(hechos);
        hechos.sort(Comparator.comparing(Hecho::fecha, Comparator.nullsLast(Comparator.<String>naturalOrder())).reversed());
        var entradas = new ArrayList<Entrada>(hechos.size());
        for (var h : hechos) {
            var ambiente = h.ambienteId() == null ? null : ctx.ambientePorId.get(h.ambienteId());
            var carId = h.carId() != null ? h.carId() : ambiente == null ? null : ambiente.carId();
            var car = carId == null ? null : ctx.carPorId.get(carId);
            var modulo = ambiente == null ? null : ctx.moduloPorId.get(ambiente.moduloId());
            var ubicacion = ubicacion(car == null ? "Centro no disponible" : car.nombre(), modulo == null ? null : modulo.nombre(),
                    ambiente == null ? null : ambiente.nombre());
            var fila = new Fila(h.id(), h.tipo(), h.fecha(), h.titulo(), h.anulado(), carId, h.ambienteId(), ubicacion,
                    h.bienIds(), necesidad(ctx, h, pendientes));
            var busqueda = new StringBuilder();
            for (var valor : textos(ctx, h, ubicacion)) busqueda.append(valor.toLowerCase(Locale.ROOT)).append('\u0000');
            entradas.add(new Entrada(fila, h.fechaRegistro(), busqueda.toString()));
        }
        return new IndiceHechos(List.copyOf(entradas));
    }

    private static String ubicacion(String car, String modulo, String ambiente) {
        var partes = new ArrayList<String>();
        for (var p : new String[] {car, modulo, ambiente}) if (p != null && !p.isEmpty()) partes.add(p);
        return String.join(" › ", partes);
    }

    private static List<String> textos(Contexto ctx, Hecho h, String ubicacion) {
        var valores = new ArrayList<String>();
        valores.add(h.titulo() == null ? "" : h.titulo());
        valores.add(ubicacion);
        h.bienIds().forEach(id -> {
            var bien = ctx.bienPorId.get(id);
            valores.add(bien == null || bien.nombre() == null ? "" : bien.nombre());
        });
        valores.addAll(h.bienIds());
        return valores;
    }

    // ---------- Estado de necesidad (estadoNecesidad / estadoDeBien de la SPA) ----------

    private static Necesidad necesidad(Contexto ctx, Hecho h, Set<String> pendientes) {
        if (h.anulado()) return ANULADO;
        boolean algunaRequiere = h.bienIds().stream().anyMatch(h::requiereReposicion);
        if (h.requiereEvaluacion() && !h.atendida() && !algunaRequiere) return EVALUACION;
        var estados = h.bienIds().stream().map(id -> estadoDeBien(ctx, h, id, pendientes)).toList();
        long pendientesDelHecho = estados.stream().filter(e -> e == PENDIENTE).count();
        if (pendientesDelHecho > 0) {
            return h.bienIds().size() > 1
                    ? new Necesidad(PENDIENTE.clave(), PENDIENTE.tono(), pendientesDelHecho + (pendientesDelHecho == 1 ? " pendiente" : " pendientes"))
                    : PENDIENTE;
        }
        return estados.stream().filter(e -> e == ATENDIDA).findFirst().orElse(estados.isEmpty() ? SIN : estados.get(0));
    }

    private static Necesidad estadoDeBien(Contexto ctx, Hecho h, String bienId, Set<String> pendientes) {
        if (h.anulado()) return ANULADO;
        if ("reposicion".equals(h.tipo()) || ctx.reposicionDe(bienId) != null) return ATENDIDA;
        if (!h.esIncidencia() || !h.requiereReposicion(bienId)) return SIN;
        var bien = ctx.bienPorId.get(bienId);
        if (bien != null && bien.anulacion() == null && ctx.enBaja(bienId)) return PENDIENTE;
        return pendientes.contains(bienId) ? PENDIENTE : SIN_ABIERTA;
    }

    // ---------- Consulta ----------

    public Pagina consultar(Consulta c) {
        var texto = c.texto() == null ? "" : c.texto().toLowerCase(Locale.ROOT);
        var coincidencias = entradas.stream().filter(e -> admite(e, c, texto)).toList();
        int tamano = Math.max(1, c.tamano());
        int paginas = Math.max(1, (int) Math.ceil(coincidencias.size() / (double) tamano));
        int pagina = Math.min(Math.max(1, c.pagina()), paginas);
        var filas = coincidencias.stream().skip((long) (pagina - 1) * tamano).limit(tamano).map(Entrada::fila).toList();
        String hechoCarId = null;
        Boolean hechoAnulado = null;
        Integer paginaDelHecho = null;
        if (c.hechoId() != null) {
            for (int i = 0; i < coincidencias.size(); i++) {
                if (coincidencias.get(i).fila().id().equals(c.hechoId())) {
                    paginaDelHecho = i / tamano + 1;
                    break;
                }
            }
            var pedido = entradas.stream().map(Entrada::fila).filter(f -> f.id().equals(c.hechoId())).findFirst();
            hechoCarId = pedido.map(Fila::carId).orElse(null);
            hechoAnulado = pedido.map(Fila::anulado).orElse(null);
        }
        return new Pagina(coincidencias.size(), pagina, tamano, filas, hechoCarId, hechoAnulado, paginaDelHecho);
    }

    private static boolean admite(Entrada e, Consulta c, String texto) {
        var f = e.fila();
        if (!c.inactivos() && f.anulado()) return false;
        if (c.periodo() != null && !(c.periodo().deCentro(f.carId()) && c.periodo().incluye(e.registrado()))) return false;
        if (c.ambienteId() != null && !c.ambienteId().equals(f.ambienteId())) return false;
        if (c.tipo() != null && !c.tipo().equals(f.tipo())) return false;
        if (c.necesidad() != null && !c.necesidad().equals(f.necesidad().clave())) return false;
        return texto.isEmpty() || e.busqueda().contains(texto);
    }
}
