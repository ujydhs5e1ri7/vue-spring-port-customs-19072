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
import port.customs.model.ReleaseDto;

@Repository
public class ReleaseRepository {

    private static final String BASE_SELECT = """
            SELECT r.id, r.container_id, c.container_no, r.idempotency_key, r.release_code,
                   r.broker_code, r.pickup_slot_at, r.duty_paid_usd, r.released_at, c.version
            FROM customs_releases r
            JOIN containers c ON c.id = r.container_id
            """;

    private final NamedParameterJdbcTemplate jdbc;

    public ReleaseRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<ReleaseDto> findAll() {
        String sql = BASE_SELECT + " ORDER BY r.id DESC";
        return jdbc.query(sql, (rs, rowNum) -> mapRow(rs, false));
    }

    public Optional<ReleaseDto> findByIdempotencyKey(String idempotencyKey) {
        String sql = BASE_SELECT + " WHERE r.idempotency_key = :key ORDER BY r.id ASC LIMIT 1";
        List<ReleaseDto> rows = jdbc.query(
                sql,
                new MapSqlParameterSource("key", idempotencyKey),
                (rs, rowNum) -> mapRow(rs, true));
        return rows.stream().findFirst();
    }

    public long insertRelease(
            long containerId,
            String idempotencyKey,
            String releaseCode,
            String brokerCode,
            OffsetDateTime pickupSlotAt,
            BigDecimal dutyPaidUsd) {
        String sql = """
                INSERT INTO customs_releases
                    (container_id, idempotency_key, release_code, broker_code,
                     pickup_slot_at, duty_paid_usd, released_at)
                VALUES
                    (:containerId, :idempotencyKey, :releaseCode, :brokerCode,
                     :pickupSlotAt, :dutyPaidUsd, NOW())
                RETURNING id
                """;
        MapSqlParameterSource params = new MapSqlParameterSource()
                .addValue("containerId", containerId)
                .addValue("idempotencyKey", idempotencyKey)
                .addValue("releaseCode", releaseCode)
                .addValue("brokerCode", brokerCode)
                .addValue("pickupSlotAt", pickupSlotAt)
                .addValue("dutyPaidUsd", dutyPaidUsd.setScale(2, RoundingMode.HALF_UP));
        Long id = jdbc.queryForObject(sql, params, Long.class);
        if (id == null) {
            throw new IllegalStateException("Insert into customs_releases returned null id");
        }
        return id;
    }

    public Optional<ReleaseDto> findById(long releaseId, boolean replay) {
        String sql = BASE_SELECT + " WHERE r.id = :id";
        List<ReleaseDto> rows = jdbc.query(
                sql,
                new MapSqlParameterSource("id", releaseId),
                (rs, rowNum) -> mapRow(rs, replay));
        return rows.stream().findFirst();
    }

    private static ReleaseDto mapRow(ResultSet rs, boolean replay) throws SQLException {
        return new ReleaseDto(
                rs.getLong("id"),
                rs.getLong("container_id"),
                rs.getString("container_no"),
                rs.getString("idempotency_key"),
                rs.getString("release_code"),
                rs.getString("broker_code"),
                rs.getObject("pickup_slot_at", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC),
                rs.getBigDecimal("duty_paid_usd").setScale(2, RoundingMode.HALF_UP),
                rs.getObject("released_at", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC),
                rs.getLong("version"),
                replay);
    }
}
