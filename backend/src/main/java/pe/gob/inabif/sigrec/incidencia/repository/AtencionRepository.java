package pe.gob.inabif.sigrec.incidencia.repository;

import pe.gob.inabif.sigrec.incidencia.model.Atencion;
import java.util.List;
import java.util.Collection;
import java.util.Optional;

public interface AtencionRepository {
    List<Atencion> findByIncidenteIdOrderById(Long id);
    // SPEC 058: consulta por lote (máximo 1000 ids por llamada).
    List<Atencion> findByIncidenteIdInOrderById(Collection<Long> ids);
    Atencion save(Atencion atencion);
}
