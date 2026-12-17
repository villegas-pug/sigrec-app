package pe.gob.inabif.sigrec.bien.service;

import pe.gob.inabif.sigrec.bien.dtos.InventarioResponse;
import pe.gob.inabif.sigrec.shared.model.FiltroConsulta;

public interface InventarioConsulta {
    /** Registro sobre el que se aplica el periodo de los filtros de cabecera (SPEC 052). */
    enum Registro { BIEN, HECHO, CENTRO }

    InventarioResponse consultar(FiltroConsulta filtro, Registro registro);

    /** SPEC 059: Inicio no usa el inventario previo; con {@code incluirPrevios=false} no se consulta ni se mapea. */
    default InventarioResponse consultar(FiltroConsulta filtro, Registro registro, boolean incluirPrevios) {
        return consultar(filtro, registro);
    }

    default InventarioResponse consultar() { return consultar(FiltroConsulta.TODO, null); }

    /** Para el cálculo de Inicio: todo el inventario, sin los bienes previos. */
    default InventarioResponse consultarSinPrevios() { return consultar(FiltroConsulta.TODO, null, false); }
}
