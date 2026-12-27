package port.customs.model;

import com.fasterxml.jackson.annotation.JsonFormat;
import java.math.BigDecimal;
import java.time.OffsetDateTime;

public record ManifestUploadDto(
        long id,
        long vesselId,
        String vesselCode,
        String manifestRef,
        String filename,
        String contentType,
        long fileSizeBytes,
        String sha256Hex,
        String declarantCode,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime berthWindowAt,
        @JsonFormat(shape = JsonFormat.Shape.STRING)
        BigDecimal totalDeclaredDutyUsd,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime uploadedAt
) {
}
