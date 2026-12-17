package pe.gob.inabif.sigrec;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.List;
import org.junit.jupiter.api.Test;
import pe.gob.inabif.sigrec.inicio.calculo.CalculoInicio;
import pe.gob.inabif.sigrec.inicio.calculo.IndiceHechos;
import pe.gob.inabif.sigrec.inicio.dtos.InicioDatosResponse;
import pe.gob.inabif.sigrec.shared.model.FiltroConsulta;

/** SPEC 060: el índice de hechos de Incidencias se construye y se consulta sobre los casos compartidos de Inicio. */
class IndiceHechosTest {
    private final ObjectMapper json = new ObjectMapper().findAndRegisterModules();

    private IndiceHechos.Pagina consultar(IndiceHechos indice, int pagina, int tamano, boolean inactivos, String texto) {
        return indice.consultar(new IndiceHechos.Consulta(FiltroConsulta.TODO, null, null, null, texto, inactivos, pagina, tamano, null));
    }

    @Test
    void construyeYPaginaSobreLosCasosDeInicio() throws Exception {
        var casos = json.readTree(Path.of("src/test/resources/resumen-inicio-casos.json").toFile());
        for (var caso : casos) {
            var datos = json.treeToValue(caso.get("datos"), InicioDatosResponse.class);
            var calculo = CalculoInicio.calcularConHechos(datos, List.of(), LocalDate.parse(caso.get("hoy").asText()));
            var indice = calculo.hechos();
            assertNotNull(indice);
            var todos = consultar(indice, 1, 200, true, null);
            var vigentes = consultar(indice, 1, 200, false, null);
            assertTrue(vigentes.total() <= todos.total());
            assertEquals(todos.filas().size(), todos.total());
            // Paginar de 1 en 1 recorre los mismos hechos en el mismo orden.
            for (int i = 0; i < todos.total(); i++) {
                assertEquals(todos.filas().get(i).id(), consultar(indice, i + 1, 1, true, null).filas().get(0).id());
            }
            // Todo hecho anulado figura como «Anulado».
            todos.filas().stream().filter(IndiceHechos.Fila::anulado)
                    .forEach(f -> assertEquals("anulado", f.necesidad().clave()));
            assertEquals(0, consultar(indice, 1, 50, true, "\u0001sin-coincidencia").total());
        }
    }
}
