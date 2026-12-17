package pe.gob.inabif.sigrec.centro.dtos;

import java.util.List;

/**
 * SPEC 058: resultados del buscador global calculados en el servidor. {@code id} es el código o rótulo de la entidad;
 * {@code carId} el centro al que pertenece; {@code extra} guarda el tipo de servicio (solo en servicios).
 */
public record BusquedaGlobalResponse(List<Item> items) {
    public record Item(String tipo, String id, String titulo, String detalle, String carId, String extra) {}
}
