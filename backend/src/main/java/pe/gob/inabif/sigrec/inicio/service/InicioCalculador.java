package pe.gob.inabif.sigrec.inicio.service;

import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import pe.gob.inabif.sigrec.catalogo.model.Catalogo;
import pe.gob.inabif.sigrec.catalogo.service.CatalogoService;
import pe.gob.inabif.sigrec.inicio.calculo.CalculoInicio;
import pe.gob.inabif.sigrec.shared.model.Hoy;

/**
 * SPEC 044. Reúne las colecciones que ya consultan los demás módulos (cada una con su propio control de acceso y su ámbito) y
 * las entrega al cálculo puro. Una sola transacción de solo lectura comparte las entidades cargadas. SPEC 060: es el cálculo
 * costoso que {@link InicioResumenCache} comparte entre usuarios.
 */
@Service
@RequiredArgsConstructor
public class InicioCalculador {
    private final InicioService inicio;
    private final CatalogoService catalogos;

    @Transactional(readOnly = true)
    public CalculoInicio.Calculo calcular() {
        var datos = inicio.consultar();
        List<String> elementosBase = catalogos.elementosBase().stream().map(Catalogo::codigo).toList();
        return CalculoInicio.calcularConHechos(datos, elementosBase, Hoy.fecha());
    }
}
