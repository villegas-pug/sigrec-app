package pe.gob.inabif.sigrec.inicio.service;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import pe.gob.inabif.sigrec.inicio.calculo.CalculoInicio;
import pe.gob.inabif.sigrec.inicio.dtos.ResumenInicioResponse;
import pe.gob.inabif.sigrec.security.Acceso;

import static org.assertj.core.api.Assertions.assertThat;

/** SPEC 060: instantánea compartida del resumen de Inicio. */
class InicioResumenCacheTest {
    private static final List<Acceso.Asignacion> AMBITO = List.of();

    /** Reloj manual para probar la caducidad sin esperar. */
    private static final class RelojManual extends Clock {
        Instant ahora = Instant.parse("2026-06-01T12:00:00Z");
        @Override public java.time.ZoneId getZone() { return ZoneOffset.UTC; }
        @Override public Clock withZone(java.time.ZoneId zone) { return this; }
        @Override public Instant instant() { return ahora; }
    }

    private static CalculoInicio.Calculo resumen() { return new CalculoInicio.Calculo(new ResumenInicioResponse(List.of(), null, null, null), null); }

    @Test
    void reutilizaLaInstantaneaVigente() {
        var cache = new InicioResumenCache(Duration.ofSeconds(30), new RelojManual());
        var calculos = new AtomicInteger();
        var primero = cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        var segundo = cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        assertThat(calculos.get()).isEqualTo(1);
        assertThat(segundo).isSameAs(primero);
    }

    @Test
    void recalculaAlCaducar() {
        var reloj = new RelojManual();
        var cache = new InicioResumenCache(Duration.ofSeconds(30), reloj);
        var calculos = new AtomicInteger();
        cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        reloj.ahora = reloj.ahora.plusSeconds(31);
        cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        assertThat(calculos.get()).isEqualTo(2);
    }

    @Test
    void unaEscrituraLaInvalida() {
        var cache = new InicioResumenCache(Duration.ofSeconds(30), new RelojManual());
        var calculos = new AtomicInteger();
        cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        cache.invalidar();
        cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        assertThat(calculos.get()).isEqualTo(2);
    }

    @Test
    void sinVigenciaNoGuardaInstantanea() {
        var cache = new InicioResumenCache(Duration.ZERO, new RelojManual());
        var calculos = new AtomicInteger();
        cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        cache.obtener(AMBITO, () -> { calculos.incrementAndGet(); return resumen(); });
        assertThat(calculos.get()).isEqualTo(2);
    }

    @Test
    void peticionesSimultaneasCompartenUnSoloCalculo() throws Exception {
        var cache = new InicioResumenCache(Duration.ofSeconds(30), new RelojManual());
        var calculos = new AtomicInteger();
        var arranque = new CountDownLatch(1);
        var hilos = Executors.newFixedThreadPool(8);
        try {
            var futuros = new java.util.ArrayList<java.util.concurrent.Future<CalculoInicio.Calculo>>();
            for (int i = 0; i < 8; i++) {
                futuros.add(hilos.submit(() -> {
                    arranque.await();
                    return cache.obtener(AMBITO, () -> {
                        calculos.incrementAndGet();
                        try { Thread.sleep(300); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
                        return resumen();
                    });
                }));
            }
            arranque.countDown();
            for (var f : futuros) assertThat(f.get(10, TimeUnit.SECONDS)).isNotNull();
        } finally {
            hilos.shutdownNow();
        }
        assertThat(calculos.get()).isEqualTo(1);
    }

    @Test
    void conRefrescoAsincronoCaducadaSirveLaAnteriorSinEsperar() throws Exception {
        var reloj = new RelojManual();
        var cache = new InicioResumenCache(Duration.ofSeconds(30), reloj, true);
        var primero = cache.obtener(AMBITO, InicioResumenCacheTest::resumen);
        reloj.ahora = reloj.ahora.plusSeconds(31);
        var liberar = new CountDownLatch(1);
        var terminado = new CountDownLatch(1);
        var servido = cache.obtener(AMBITO, () -> {
            try { liberar.await(5, TimeUnit.SECONDS); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            terminado.countDown();
            return resumen();
        });
        // Se devuelve al instante la instantánea anterior aunque el recálculo siga bloqueado.
        assertThat(servido).isSameAs(primero);
        liberar.countDown();
        assertThat(terminado.await(5, TimeUnit.SECONDS)).isTrue();
    }
}
