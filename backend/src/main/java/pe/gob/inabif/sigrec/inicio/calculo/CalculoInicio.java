package pe.gob.inabif.sigrec.inicio.calculo;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import pe.gob.inabif.sigrec.inicio.dtos.InicioDatosResponse;
import pe.gob.inabif.sigrec.inicio.dtos.ResumenInicioResponse;

/**
 * SPEC 044. Punto de entrada del cálculo de Inicio: recibe las colecciones ya filtradas por el ámbito del usuario y la fecha
 * de hoy, y devuelve los indicadores, la situación por centro y los avisos. No depende de Spring ni de la base de datos.
 */
public final class CalculoInicio {
    private CalculoInicio() {}

    /**
     * @param elementosBase códigos (en minúsculas) del catálogo {@code ELEMENTO_BASE}; se añaden los elementos que la SPA
     *                      conserva por omisión
     * @param hoy           fecha actual en {@code America/Lima}; el año de revisión de las necesidades es el siguiente
     */
    public static ResumenInicioResponse calcular(InicioDatosResponse datos, List<String> elementosBase, LocalDate hoy) {
        return calcular(datos, elementosBase, hoy, false).resumen();
    }

    /** SPEC 060: resultado compartido: el resumen de Inicio y el índice de hechos de Incidencias salen de los mismos datos. */
    public record Calculo(ResumenInicioResponse resumen, IndiceHechos hechos) {}

    public static Calculo calcularConHechos(InicioDatosResponse datos, List<String> elementosBase, LocalDate hoy) {
        return calcular(datos, elementosBase, hoy, true);
    }

    private static Calculo calcular(InicioDatosResponse datos, List<String> elementosBase, LocalDate hoy, boolean conHechos) {
        var base = new ArrayList<>(elementosBase);
        for (var predeterminado : ReglasInicio.ELEMENTOS_BASE_PREDETERMINADOS) if (!base.contains(predeterminado)) base.add(predeterminado);

        var ctx = new Contexto(datos, base, hoy);
        int anioServicios = hoy.getYear();
        var necesidades = NecesidadesCalculo.calcular(ctx, hoy.getYear() + 1, ctx.idsCarsVigentes());
        var controles = new ControlesCalculo(ctx);
        var servicios = new ServiciosCalculo(ctx);
        var movilidad = new Movilidad(ctx);

        var filas = new SituacionCentros(ctx, necesidades, controles, servicios, movilidad, anioServicios).filas();
        var avisos = new AvisosCalculo(ctx, necesidades, controles, servicios, movilidad, anioServicios).calcular();
        var recorridos = movilidad.recorridos();

        // Módulos y ambientes vigentes de los centros vigentes (SPEC 020).
        long modulos = ctx.carsVigentes.stream().mapToLong(c -> ctx.modulosDeCar(c.id()).size()).sum();
        long ambientes = ctx.carsVigentes.stream().mapToLong(c -> ctx.ambientesDeCar(c.id()).size()).sum();
        var resumen = new ResumenInicioResponse(
                filas,
                new ResumenInicioResponse.Jerarquia(ctx.carsVigentes.size(), modulos, ambientes),
                new ResumenInicioResponse.Recorridos(recorridos.size(), recorridos.stream().filter(r -> r.estado().equals("no_comparable")).count()),
                avisos);
        return new Calculo(resumen, conHechos ? IndiceHechos.construir(ctx, hoy.getYear() + 1) : null);
    }
}
