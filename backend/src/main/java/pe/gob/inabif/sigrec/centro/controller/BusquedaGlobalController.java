package pe.gob.inabif.sigrec.centro.controller;

import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;
import pe.gob.inabif.sigrec.centro.dtos.BusquedaGlobalResponse;
import pe.gob.inabif.sigrec.centro.repository.BusquedaGlobalRepository;
import pe.gob.inabif.sigrec.security.Acceso;
import pe.gob.inabif.sigrec.shared.response.ApiResponse;

/** SPEC 058: buscador global en el servidor; solo devuelve entidades de los centros del ámbito del usuario. */
@RestController
@RequiredArgsConstructor
@RequestMapping("/api/v1/busqueda")
public class BusquedaGlobalController {
    private final BusquedaGlobalRepository busqueda;
    private final Acceso acceso;

    @GetMapping
    public ApiResponse<BusquedaGlobalResponse> buscar(@RequestParam String q) {
        String texto = q.strip();
        int longitud = texto.codePointCount(0, texto.length());
        if (longitud < 2 || longitud > 240) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Revise el texto de búsqueda.");
        }
        var grants = acceso.consultaCentros();
        var codigos = grants.stream().anyMatch(Acceso.Asignacion::global) ? null
                : grants.stream().filter(a -> a.centro() != null).map(a -> a.centro().codigo()).distinct().toList();
        return ApiResponse.ok(busqueda.buscar(texto, codigos));
    }
}
