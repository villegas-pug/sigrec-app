package pe.gob.inabif.sigrec.inicio.service;

import jakarta.annotation.PreDestroy;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;
import pe.gob.inabif.sigrec.security.Acceso;

/**
 * SPEC 060. Calienta la instantánea compartida de Inicio y de Incidencias para que ningún usuario pague el cálculo en frío:
 * al arrancar y, tras una escritura, cuando la API queda en reposo ({@code sigrec.inicio.calentamiento-espera-segundos}, 3 por
 * defecto; las escrituras seguidas reinician la espera). Solo aplica con la autorización desactivada, donde el ámbito no depende
 * del usuario; con autorización cada ámbito se calcula en su primera petición.
 */
@Component
public class CalentadorResumenInicio {
    private static final Logger log = LoggerFactory.getLogger(CalentadorResumenInicio.class);

    private final InicioResumenCache cache;
    private final InicioCalculador calculador;
    private final Acceso acceso;
    private final long espera;
    private final ScheduledExecutorService ejecutor = Executors.newSingleThreadScheduledExecutor(r -> {
        var hilo = new Thread(r, "calentador-inicio");
        hilo.setDaemon(true);
        return hilo;
    });
    private ScheduledFuture<?> pendiente;

    public CalentadorResumenInicio(InicioResumenCache cache, InicioCalculador calculador, Acceso acceso,
                                   @Value("${sigrec.inicio.calentamiento-espera-segundos:3}") long espera) {
        this.cache = cache;
        this.calculador = calculador;
        this.acceso = acceso;
        this.espera = Math.max(0, espera);
    }

    @EventListener(ApplicationReadyEvent.class)
    void alArrancar() {
        programar(0);
    }

    /** Pide recalcular cuando pase la espera sin nuevas escrituras. */
    public void programar() {
        programar(espera);
    }

    private synchronized void programar(long segundos) {
        if (!cache.habilitada() || ejecutor.isShutdown()) return;
        if (pendiente != null) pendiente.cancel(false);
        pendiente = ejecutor.schedule(this::calentar, segundos, TimeUnit.SECONDS);
    }

    private void calentar() {
        try {
            cache.obtener(acceso.consultaCentros("inicio"), calculador::calcular);
        } catch (RuntimeException e) {
            // Sin petición no siempre hay ámbito (autorización activa) o la base no responde: se calculará en la primera petición.
            log.debug("No se pudo calentar la instantánea de Inicio: {}", e.toString());
        }
    }

    @PreDestroy
    void detener() {
        ejecutor.shutdownNow();
    }
}
