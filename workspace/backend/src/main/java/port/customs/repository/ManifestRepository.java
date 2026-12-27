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
import port.customs.model.ManifestUploadDto;

@Repository
public class ManifestRepository {

    private static final String BASE_SELECT = """
            SELECT m.id, m.vessel_id, v.vessel_code, m.manifest_ref, m.filename,
                   m.content_type, m.file_size_bytes, m.sha256_hex, m.declarant_code,
                   m.berth_window_at, m.total_declared_duty_usd, m.uploaded_at
            FROM manifest_uploads m
            JOIN vessels v ON v.id = m.vessel_id
            """;

    private final NamedParameterJdbcTemplate jdbc;

    public ManifestRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<ManifestUploadDto> findAll() {
        String sql = BASE_SELECT + " ORDER BY m.id DESC";
        return jdbc.query(sql, (rs, rowNum) -> mapRow(rs));
    }

    public boolean existsByManifestRef(String manifestRef) {
        String sql = "SELECT COUNT(*) FROM manifest_uploads WHERE manifest_ref = :ref";
        Long count = jdbc.queryForObject(
                sql, new MapSqlParameterSource("ref", manifestRef), Long.class);
        return count != null && count > 0L;
    }

    public long insertManifest(
            long vesselId,
            String manifestRef,
            String filename,
            String contentType,
            long fileSizeBytes,
            String sha256Hex,
            String declarantCode,
            OffsetDateTime berthWindowAt,
            BigDecimal totalDeclaredDutyUsd) {
        String sql = """
                INSERT INTO manifest_uploads
                    (vessel_id, manifest_ref, filename, content_type, file_size_bytes,
                     sha256_hex, declarant_code, berth_window_at, total_declared_duty_usd, uploaded_at)
                VALUES
                    (:vesselId, :manifestRef, :filename, :contentType, :fileSizeBytes,
                     :sha256Hex, :declarantCode, :berthWindowAt, :totalDeclaredDutyUsd, NOW())
                RETURNING id
                """;
        MapSqlParameterSource params = new MapSqlParameterSource()
                .addValue("vesselId", vesselId)
                .addValue("manifestRef", manifestRef)
                .addValue("filename", filename)
                .addValue("contentType", contentType)
                .addValue("fileSizeBytes", fileSizeBytes)
                .addValue("sha256Hex", sha256Hex)
                .addValue("declarantCode", declarantCode)
                .addValue("berthWindowAt", berthWindowAt)
                .addValue("totalDeclaredDutyUsd", totalDeclaredDutyUsd.setScale(2, RoundingMode.HALF_UP));
        Long id = jdbc.queryForObject(sql, params, Long.class);
        if (id == null) {
            throw new IllegalStateException("Insert into manifest_uploads returned null id");
        }
        return id;
    }

    public Optional<ManifestUploadDto> findById(long manifestId) {
        String sql = BASE_SELECT + " WHERE m.id = :id";
        List<ManifestUploadDto> rows = jdbc.query(
                sql,
                new MapSqlParameterSource("id", manifestId),
                (rs, rowNum) -> mapRow(rs));
        return rows.stream().findFirst();
    }

    private static ManifestUploadDto mapRow(ResultSet rs) throws SQLException {
        return new ManifestUploadDto(
                rs.getLong("id"),
                rs.getLong("vessel_id"),
                rs.getString("vessel_code"),
                rs.getString("manifest_ref"),
                rs.getString("filename"),
                rs.getString("content_type"),
                rs.getLong("file_size_bytes"),
                rs.getString("sha256_hex"),
                rs.getString("declarant_code"),
                rs.getObject("berth_window_at", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC),
                rs.getBigDecimal("total_declared_duty_usd").setScale(2, RoundingMode.HALF_UP),
                rs.getObject("uploaded_at", OffsetDateTime.class)
                        .withOffsetSameInstant(ZoneOffset.UTC));
    }
}
