package port.customs.repository;

import java.math.RoundingMode;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;
import port.customs.model.ContainerDto;

@Repository
public class ContainerRepository {

    private static final String SELECT_COLUMNS = """
            SELECT c.id, c.container_no, c.bill_of_lading, c.vessel_id,
                   v.vessel_code, v.berth_code, c.hs_code,
                   c.declared_value_usd, c.duty_rate_pct, c.duty_amount_usd,
                   c.clearance_status, c.berth_pickup_at, c.consignee_code,
                   (SELECT COUNT(*) FROM customs_holds h
                    WHERE h.container_id = c.id AND h.hold_status = 'ACTIVE') AS active_hold_count,
                   c.version, c.updated_at
            FROM containers c
            JOIN vessels v ON v.id = c.vessel_id
            """;

    private final NamedParameterJdbcTemplate jdbc;

    public ContainerRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<ContainerDto> findPage(
            int page, int size, Long vesselId, String status, String query) {
        MapSqlParameterSource params = new MapSqlParameterSource();
        String where = buildWhereClause(vesselId, status, query, params);
        params.addValue("limit", size);
        params.addValue("offset", (long) page * size);
        String sql = SELECT_COLUMNS + where + " ORDER BY c.id ASC LIMIT :limit OFFSET :offset";
        return jdbc.query(sql, params, (rs, rowNum) -> mapRow(rs));
    }

    public long countFiltered(Long vesselId, String status, String query) {
        MapSqlParameterSource params = new MapSqlParameterSource();
        String where = buildWhereClause(vesselId, status, query, params);
        String sql = "SELECT COUNT(*) FROM containers c " + where;
        Long count = jdbc.queryForObject(sql, params, Long.class);
        return count != null ? count : 0L;
    }

    public Optional<ContainerDto> findById(long containerId) {
        String sql = SELECT_COLUMNS + " WHERE c.id = :id";
        List<ContainerDto> rows = jdbc.query(
                sql,
                new MapSqlParameterSource("id", containerId),
                (rs, rowNum) -> mapRow(rs));
        return rows.stream().findFirst();
    }

    public int updateBerthPickupUnchecked(long containerId, OffsetDateTime pickupAt) {
        String sql = """
                UPDATE containers
                SET berth_pickup_at = :pickupAt, version = version + 1, updated_at = NOW()
                WHERE id = :id
                """;
        MapSqlParameterSource params = new MapSqlParameterSource()
                .addValue("id", containerId)
                .addValue("pickupAt", pickupAt);
        return jdbc.update(sql, params);
    }

    public int markReleasedUnchecked(long containerId, OffsetDateTime pickupSlotAt) {
        String sql = """
                UPDATE containers
                SET clearance_status = 'RELEASED',
                    berth_pickup_at = :pickupSlotAt,
                    version = version + 1,
                    updated_at = NOW()
                WHERE id = :id
                """;
        MapSqlParameterSource params = new MapSqlParameterSource()
                .addValue("id", containerId)
                .addValue("pickupSlotAt", pickupSlotAt);
        return jdbc.update(sql, params);
    }

    private static String buildWhereClause(
            Long vesselId, String status, String query, MapSqlParameterSource params) {
        List<String> clauses = new ArrayList<>();
        if (vesselId != null) {
            clauses.add("c.vessel_id = :vesselId");
            params.addValue("vesselId", vesselId);
        }
        if (status != null && !status.isBlank()) {
            clauses.add("c.clearance_status = :status");
            params.addValue("status", status.trim().toUpperCase());
        }
        if (query != null && !query.isBlank()) {
            clauses.add("(LOWER(c.container_no) LIKE :q OR LOWER(c.bill_of_lading) LIKE :q OR LOWER(c.hs_code) LIKE :q)");
            params.addValue("q", "%" + query.trim().toLowerCase() + "%");
        }
        return clauses.isEmpty() ? "" : " WHERE " + String.join(" AND ", clauses);
    }

    private static ContainerDto mapRow(ResultSet rs) throws SQLException {
        return new ContainerDto(
                rs.getLong("id"),
                rs.getString("container_no"),
                rs.getString("bill_of_lading"),
                rs.getLong("vessel_id"),
                rs.getString("vessel_code"),
                rs.getString("berth_code"),
                rs.getString("hs_code"),
                rs.getBigDecimal("declared_value_usd").setScale(2, RoundingMode.HALF_UP),
                rs.getBigDecimal("duty_rate_pct").setScale(4, RoundingMode.HALF_UP),
                rs.getBigDecimal("duty_amount_usd").setScale(2, RoundingMode.HALF_UP),
                rs.getString("clearance_status"),
                rs.getObject("berth_pickup_at", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC),
                rs.getString("consignee_code"),
                rs.getInt("active_hold_count"),
                rs.getLong("version"),
                rs.getObject("updated_at", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC));
    }
}
