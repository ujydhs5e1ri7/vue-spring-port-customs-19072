package port.customs.repository;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Optional;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;
import port.customs.model.VesselDto;

@Repository
public class VesselRepository {

    private static final String BASE_SELECT = """
            SELECT v.id, v.vessel_code, v.vessel_name, v.imo_number, v.berth_code,
                   v.berth_window_start, v.berth_window_end, v.port_status,
                   COUNT(c.id) AS container_count,
                   COALESCE(SUM(c.duty_amount_usd), 0.00) AS vessel_duty_total_usd
            FROM vessels v
            LEFT JOIN containers c ON c.vessel_id = v.id
            """;

    private final NamedParameterJdbcTemplate jdbc;

    public VesselRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<VesselDto> findAll() {
        String sql = BASE_SELECT + " GROUP BY v.id ORDER BY v.id ASC";
        return jdbc.query(sql, (rs, rowNum) -> mapRow(rs));
    }

    public Optional<VesselDto> findById(long vesselId) {
        String sql = BASE_SELECT + " WHERE v.id = :vesselId GROUP BY v.id";
        List<VesselDto> rows = jdbc.query(
                sql,
                new MapSqlParameterSource("vesselId", vesselId),
                (rs, rowNum) -> mapRow(rs));
        return rows.stream().findFirst();
    }

    private static VesselDto mapRow(ResultSet rs) throws SQLException {
        BigDecimal total = rs.getBigDecimal("vessel_duty_total_usd");
        return new VesselDto(
                rs.getLong("id"),
                rs.getString("vessel_code"),
                rs.getString("vessel_name"),
                rs.getString("imo_number"),
                rs.getString("berth_code"),
                rs.getObject("berth_window_start", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC),
                rs.getObject("berth_window_end", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC),
                rs.getString("port_status"),
                rs.getInt("container_count"),
                total.setScale(2, RoundingMode.HALF_UP));
    }
}
