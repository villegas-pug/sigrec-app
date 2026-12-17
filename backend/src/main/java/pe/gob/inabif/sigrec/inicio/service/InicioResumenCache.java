package pe.gob.inabif.sigrec.inicio.service;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicLong;
import java.util.function.Supplier;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import pe.gob.inabif.sigrec.inicio.calculo.CalculoInicio;
import pe.gob.inabif.sigrec.security.Acceso;
import pe.gob.inabif.sigrec.shared.model.Hoy;

/**
 * SPEC 060. Instantánea compartida del resumen de Inicio. El cálculo recorre toda la base y su resultado solo depende del
 * ámbito del usuario (sus concesiones) y de la fecha, así que se calcula una vez y se sirve a todos los que comparten ámbito.
 *
 * <ul>
 *   <li>Vigente: se devuelve al instante (hasta {@code sigrec.inicio.cache-segundos}; 0 la desactiva).</li>
 *   <li>Caducada por tiempo: un solo hilo la recalcula y los demás reciben la instantánea anterior sin esperar.</li>
 *   <li>Invalidada por una escritura, de otro día o inexistente: se espera al cálculo, que se comparte (<i>single-flight</i>).</li>
 * </ul>
 * Los cambios hechos fuera de la API se ven como máximo tras {@code cache-segundos}.
 */
@Component
public class InicioResumenCache {
    private record Entrada(CalculoInicio.Calculo valor, Instant creada, LocalDate dia, long version) {}

    private final Map<List<Acceso.Asignacion>, Entrada> entradas = new ConcurrentHashMap<>();
    private final Map<List<Acceso.Asignacion>, CompletableFuture<Entrada>> enCurso = new ConcurrentHashMap<>();
    private final AtomicLong version = new AtomicLong();
    private final Duration vigencia;
    private final Clock reloj;
    // Con la autorización desactivada el cálculo no depende de la petición y puede refrescarse en segundo plano.
    private final boolean refrescoAsincrono;
    private final Executor refrescador = Executors.newCachedThreadPool(r -> {
        var hilo = new Thread(r, "refresco-inicio");
        hilo.setDaemon(true);
        return hilo;
    });

    @Autowired
    public InicioResumenCache(@Value("${sigrec.inicio.cache-segundos:30}") long segundos,
                              @Value("${sigrec.security.autorizacion:false}") boolean autorizacion) {
        this(Duration.ofSeconds(Math.max(0, segundos)), Clock.systemUTC(), !autorizacion);
    }

    InicioResumenCache(Duration vigencia, Clock reloj) {
        this(vigencia, reloj, false);
    }

    InicioResumenCache(Duration vigencia, Clock reloj, boolean refrescoAsincrono) {
        this.vigencia = vigencia;
        this.reloj = reloj;
        this.refrescoAsincrono = refrescoAsincrono;
    }

    public boolean habilitada() {
        return !vigencia.isZero();
    }

    /** Una escritura de la API hace obsoletas todas las instantáneas. */
    public void invalidar() {
        version.incrementAndGet();
    }

    public CalculoInicio.Calculo obtener(List<Acceso.Asignacion> ambito, Supplier<CalculoInicio.Calculo> calculo) {
        var existente = entradas.get(ambito);
        var hoy = Hoy.fecha();
        if (!vigencia.isZero() && existente != null && existente.version() == version.get() && existente.dia().equals(hoy)) {
            if (Duration.between(existente.creada(), reloj.instant()).compareTo(vigencia) <= 0) return existente.valor();
            // Caducada por tiempo: solo un hilo recalcula; los demás no esperan.
            var propio = new CompletableFuture<Entrada>();
            if (enCurso.putIfAbsent(ambito, propio) != null) return existente.valor();
            if (!refrescoAsincrono) return calcular(ambito, calculo, propio).valor();
            // Nadie espera: se sirve la instantánea anterior mientras otro hilo la renueva.
            refrescador.execute(() -> {
                try {
                    calcular(ambito, calculo, propio);
                } catch (RuntimeException e) {
                    // La próxima petición lo reintenta; la instantánea anterior sigue sirviéndose hasta entonces.
                }
            });
            return existente.valor();
        }
        // Sin instantánea utilizable: se comparte el cálculo en curso o se inicia uno.
        var propio = new CompletableFuture<Entrada>();
        var otro = enCurso.putIfAbsent(ambito, propio);
        if (otro == null) return calcular(ambito, calculo, propio).valor();
        try {
            return otro.join().valor();
        } catch (CompletionException e) {
            if (e.getCause() instanceof RuntimeException r) throw r;
            throw e;
        }
    }

    private Entrada calcular(List<Acceso.Asignacion> ambito, Supplier<CalculoInicio.Calculo> calculo, CompletableFuture<Entrada> futuro) {
        // La versión se lee antes de calcular: una escritura posterior deja la instantánea ya obsoleta.
        long versionInicial = version.get();
        try {
            var entrada = new Entrada(calculo.get(), reloj.instant(), Hoy.fecha(), versionInicial);
            if (!vigencia.isZero()) entradas.put(ambito, entrada);
            futuro.complete(entrada);
            return entrada;
        } catch (RuntimeException e) {
            futuro.completeExceptionally(e);
            throw e;
        } finally {
            enCurso.remove(ambito, futuro);
        }
    }
}
