package pe.gob.inabif.sigrec.incidencia.controller;

import java.util.Set;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;
import pe.gob.inabif.sigrec.incidencia.service.ListadoHechos;
import pe.gob.inabif.sigrec.inicio.calculo.IndiceHechos;
import pe.gob.inabif.sigrec.shared.model.FiltroConsulta;
import pe.gob.inabif.sigrec.shared.response.ApiResponse;

/** SPEC 060. Lista paginada de hechos (incidentes, bajas y reposiciones) para la pantalla «Incidencias, bajas y reposiciones». */
@RestController
@RequestMapping("/api/v1/incidencias")
@RequiredArgsConstructor
class ListadoHechosController {
    private static final Set<String> NECESIDADES = Set.of("pendiente", "atendida", "sin", "anulado", "evaluacion");
    private static final int MAXIMO_POR_PAGINA = 200;

    private final ListadoHechos listado;

    @GetMapping("/hechos")
    ApiResponse<IndiceHechos.Pagina> hechos(@RequestParam(required = false) String centro,
                                           @RequestParam(required = false) Integer anio,
                                           @RequestParam(required = false) Integer mes,
                                           @RequestParam(required = false) String ambiente,
                                           @RequestParam(required = false) String tipo,
                                           @RequestParam(required = false) String necesidad,
                                           @RequestParam(required = false) String q,
                                           @RequestParam(defaultValue = "false") boolean inactivos,
                                           @RequestParam(defaultValue = "1") int pagina,
                                           @RequestParam(defaultValue = "50") int tamano,
                                           @RequestParam(required = false) String hecho) {
        if (necesidad != null && !NECESIDADES.contains(necesidad)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Estado de necesidad no válido.");
        }
        if (q != null && q.length() > 120) throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "El texto de búsqueda es demasiado largo.");
        var periodo = new FiltroConsulta(centro, anio, mes);
        var consulta = new IndiceHechos.Consulta(periodo, vacioANulo(ambiente), vacioANulo(tipo), vacioANulo(necesidad), q, inactivos,
                pagina, Math.min(Math.max(tamano, 1), MAXIMO_POR_PAGINA), vacioANulo(hecho));
        return ApiResponse.ok(listado.consultar(consulta));
    }

    private static String vacioANulo(String valor) {
        return valor == null || valor.isBlank() ? null : valor.strip();
    }
}
