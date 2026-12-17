package pe.gob.inabif.sigrec.centro.repository;

import pe.gob.inabif.sigrec.centro.dtos.BusquedaGlobalResponse;
import pe.gob.inabif.sigrec.centro.dtos.BusquedaGlobalResponse.Item;

import java.sql.Types;
import java.util.List;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

/**
 * SPEC 058: buscador global en el servidor. Busca por palabras (sin tildes) en centros, módulos, ambientes, bienes,
 * vehículos y servicios vigentes, y devuelve solo los mejores resultados: la SPA ya no descarga las colecciones para indexarlas.
 */
@Repository
public class BusquedaGlobalRepository {
    private static final int LIMITE = 12;
    private static final int MAX_PALABRAS = 8;
    private final NamedParameterJdbcTemplate jdbc;
    private final String centros;
    private final String modulos;
    private final String ambientes;
    private final String bienes;
    private final String vehiculos;
    private final String servicios;
    private final String catalogos;

    public BusquedaGlobalRepository(NamedParameterJdbcTemplate jdbc,
                                    @Value("${spring.jpa.properties.hibernate.default_schema:}") String esquema) {
        this.jdbc = jdbc;
        centros = TextoOracle.tabla(esquema, "SGR_CENTRO");
        modulos = TextoOracle.tabla(esquema, "SGR_MODULO");
        ambientes = TextoOracle.tabla(esquema, "SGR_AMBIENTE");
        bienes = TextoOracle.tabla(esquema, "SGR_BIEN");
        vehiculos = TextoOracle.tabla(esquema, "SGR_VEHICULO");
        servicios = TextoOracle.tabla(esquema, "SGR_SERVICIO");
        catalogos = TextoOracle.tabla(esquema, "SGR_CATALOGO");
    }

    /** {@code codigosCentro} nulo: todos los centros (ámbito global); vacío: ninguno. */
    public BusquedaGlobalResponse buscar(String texto, List<String> codigosCentro) {
        var palabras = TextoOracle.palabras(texto);
        if (palabras.isEmpty() || (codigosCentro != null && codigosCentro.isEmpty())) return new BusquedaGlobalResponse(List.of());
        if (palabras.size() > MAX_PALABRAS) palabras = palabras.subList(0, MAX_PALABRAS);

        var parametros = new MapSqlParameterSource().addValue("q", String.join(" ", palabras), Types.NVARCHAR);
        var condicionPalabras = new StringBuilder();
        for (int i = 0; i < palabras.size(); i++) {
            parametros.addValue("w" + i, palabras.get(i), Types.NVARCHAR);
            condicionPalabras.append(" AND INSTR(t.TEXTO, ").append(TextoOracle.sinTildes("TO_NCHAR(:w" + i + ")")).append(") > 0");
        }
        var ambito = "";
        if (codigosCentro != null) {
            parametros.addValue("codigos", codigosCentro);
            ambito = " AND c.CODIGO IN (:codigos)";
        }
        var vigente = " AND c.ESTADO = 1 AND c.ELIMINADO = 0";
        var sql = "SELECT t.TIPO, t.ID, t.TITULO, t.DETALLE, t.CAR, t.EXTRA FROM ("
                // Centros
                + " SELECT 'centro' TIPO, c.CODIGO ID, c.NOMBRE TITULO, NVL(c.DIRECCION, 'Centro') DETALLE, c.CODIGO CAR, NULL EXTRA,"
                + textoDe("c.CODIGO || ' ' || c.NOMBRE || ' ' || NVL(c.DIRECCION, '')")
                + " FROM " + centros + " c WHERE 1 = 1" + vigente + ambito
                // Módulos
                + " UNION ALL SELECT 'modulo', m.CODIGO, m.NOMBRE, c.NOMBRE || CASE WHEN LOWER(m.TIPO) = 'comun' THEN ' · Uso común' END, c.CODIGO, NULL,"
                + textoDe("m.CODIGO || ' ' || m.NOMBRE || ' ' || c.NOMBRE")
                + " FROM " + modulos + " m JOIN " + centros + " c ON c.ID = m.ID_CENTRO WHERE m.ESTADO = 1 AND m.ELIMINADO = 0" + ambito
                // Ambientes
                + " UNION ALL SELECT 'ambiente', a.CODIGO, a.NOMBRE, c.NOMBRE || ' › ' || m.NOMBRE, c.CODIGO, NULL,"
                + textoDe("a.CODIGO || ' ' || a.NOMBRE || ' ' || c.NOMBRE || ' ' || m.NOMBRE")
                + " FROM " + ambientes + " a JOIN " + modulos + " m ON m.ID = a.ID_MODULO JOIN " + centros + " c ON c.ID = m.ID_CENTRO"
                + " WHERE a.ESTADO = 1 AND a.ELIMINADO = 0" + ambito
                // Bienes (el estado de la ficha no se calcula aquí: se ve al abrirla)
                + " UNION ALL SELECT 'bien', b.ROTULO, b.NOMBRE, c.NOMBRE || ' › ' || m.NOMBRE || ' › ' || a.NOMBRE"
                + " || CASE WHEN b.CODIGO_PATRIMONIAL IS NOT NULL THEN ' · ' || b.CODIGO_PATRIMONIAL END, c.CODIGO, NULL,"
                + textoDe("b.ROTULO || ' ' || b.NOMBRE || ' ' || NVL(b.CODIGO_PATRIMONIAL, '') || ' ' || a.NOMBRE || ' ' || m.NOMBRE || ' ' || c.NOMBRE")
                + " FROM " + bienes + " b JOIN " + ambientes + " a ON a.ID = b.ID_AMBIENTE JOIN " + modulos + " m ON m.ID = a.ID_MODULO"
                + " JOIN " + centros + " c ON c.ID = m.ID_CENTRO WHERE b.ESTADO = 1 AND b.ELIMINADO = 0 AND a.ESTADO = 1 AND a.ELIMINADO = 0" + ambito
                // Vehículos
                + " UNION ALL SELECT 'vehiculo', v.CODIGO, v.TIPO || ' · placa ' || v.PLACA, c.NOMBRE, c.CODIGO, NULL,"
                + textoDe("v.CODIGO || ' ' || v.TIPO || ' ' || v.PLACA || ' ' || c.NOMBRE")
                + " FROM " + vehiculos + " v JOIN " + centros + " c ON c.ID = v.ID_CENTRO WHERE v.ESTADO = 1 AND v.ELIMINADO = 0" + ambito
                // Servicios: el tipo viaja aparte para rotularlo con el catálogo de la SPA
                + " UNION ALL SELECT 'servicio', s.CODIGO, s.PROVEEDOR, c.NOMBRE || ' · suministro ' || NVL(s.SUMINISTRO, 'no informado'), c.CODIGO, t.CODIGO,"
                + textoDe("s.CODIGO || ' ' || s.PROVEEDOR || ' ' || NVL(s.SUMINISTRO, '') || ' ' || t.NOMBRE || ' ' || c.NOMBRE")
                + " FROM " + servicios + " s JOIN " + centros + " c ON c.ID = s.ID_CENTRO JOIN " + catalogos + " t ON t.ID = s.ID_TIPO_SERVICIO"
                + " WHERE s.ESTADO = 1 AND s.ELIMINADO = 0" + ambito
                + ") t WHERE 1 = 1" + condicionPalabras
                // Relevancia: rótulo exacto, rótulo que empieza igual, título que empieza igual y el resto.
                + " ORDER BY CASE WHEN " + TextoOracle.sinTildes("t.ID") + " = " + TextoOracle.sinTildes("TO_NCHAR(:q)") + " THEN 0"
                + " WHEN INSTR(" + TextoOracle.sinTildes("t.ID") + ", " + TextoOracle.sinTildes("TO_NCHAR(:q)") + ") = 1 THEN 1"
                + " WHEN INSTR(" + TextoOracle.sinTildes("t.TITULO") + ", " + TextoOracle.sinTildes("TO_NCHAR(:q)") + ") = 1 THEN 2 ELSE 3 END,"
                + " t.TITULO, t.ID FETCH FIRST " + LIMITE + " ROWS ONLY";

        var items = jdbc.query(sql, parametros, (fila, indice) -> new Item(fila.getString("TIPO"), fila.getString("ID"),
                fila.getString("TITULO"), fila.getString("DETALLE"), fila.getString("CAR"), fila.getString("EXTRA")));
        return new BusquedaGlobalResponse(items);
    }

    /** Columna TEXTO sin tildes y en mayúsculas, sobre la que se buscan las palabras. */
    private static String textoDe(String expresion) {
        return " " + TextoOracle.sinTildes(expresion) + " TEXTO";
    }
}
