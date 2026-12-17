package pe.gob.inabif.sigrec.inicio.service;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import pe.gob.inabif.sigrec.inicio.dtos.ResumenInicioResponse;
import pe.gob.inabif.sigrec.security.Acceso;

/**
 * SPEC 044. Indicadores, situación por centro y avisos de Inicio calculados en el servidor. SPEC 060: el control de acceso se
 * comprueba en cada petición; el cálculo (que recorre toda la base) se comparte entre usuarios del mismo ámbito mediante
 * {@link InicioResumenCache}.
 */
@Service
@RequiredArgsConstructor
public class ResumenInicio {
    private final Acceso acceso;
    private final InicioCalculador calculador;
    private final InicioResumenCache cache;

    public ResumenInicioResponse consultar() {
        var ambito = acceso.consultaCentros("inicio");
        return cache.obtener(ambito, calculador::calcular).resumen();
    }
}
