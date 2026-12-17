package pe.gob.inabif.sigrec.incidencia.service;

import lombok.RequiredArgsConstructor;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import pe.gob.inabif.sigrec.inicio.calculo.IndiceHechos;
import pe.gob.inabif.sigrec.inicio.service.InicioCalculador;
import pe.gob.inabif.sigrec.inicio.service.InicioResumenCache;
import pe.gob.inabif.sigrec.security.Acceso;

/**
 * SPEC 060. Lista paginada de incidencias, bajas y reposiciones con su estado de necesidad. Usa la misma instantánea
 * compartida que Inicio ({@link InicioResumenCache}): el índice se calcula una vez por ámbito y se consulta en memoria.
 */
@Service
@RequiredArgsConstructor
public class ListadoHechos {
    private final Acceso acceso;
    private final InicioCalculador calculador;
    private final InicioResumenCache cache;

    public IndiceHechos.Pagina consultar(IndiceHechos.Consulta consulta) {
        var ambito = acceso.consultaCentros("incidencias");
        // Los datos de la instantánea se leen con el ámbito de Inicio: ambos deben coincidir para no ampliar lo visible.
        if (!ambito.equals(acceso.consultaCentros("inicio"))) throw new AccessDeniedException("Consulta de incidencias no autorizada.");
        return cache.obtener(ambito, calculador::calcular).hechos().consultar(consulta);
    }
}
