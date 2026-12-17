package pe.gob.inabif.sigrec.incidencia.repository;

import pe.gob.inabif.sigrec.incidencia.model.BienImplicado;
import java.util.List;
import java.util.Collection;
import java.util.Optional;

public interface BienImplicadoRepository {
    List<BienImplicado> findByIncidenteIdOrderById(Long id);
    List<BienImplicado> findByBajaIdOrderById(Long id);
    List<BienImplicado> findByReposicionIdOrderById(Long id);
    List<BienImplicado> findByBienIdOrderById(Long id);
    // SPEC 058: consultas por lote (máximo 1000 ids por llamada, límite del IN de Oracle).
    List<BienImplicado> findByIncidenteIdInOrderById(Collection<Long> ids);
    List<BienImplicado> findByBajaIdInOrderById(Collection<Long> ids);
    List<BienImplicado> findByReposicionIdInOrderById(Collection<Long> ids);
    BienImplicado save(BienImplicado vinculo);
}
