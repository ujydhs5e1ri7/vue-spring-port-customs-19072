package port.customs.model;

import com.fasterxml.jackson.annotation.JsonFormat;
import java.math.BigDecimal;
import java.time.OffsetDateTime;

public record ReleaseDto(
        long id,
        long containerId,
        String containerNo,
        String idempotencyKey,
        String releaseCode,
        String brokerCode,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime pickupSlotAt,
        @JsonFormat(shape = JsonFormat.Shape.STRING)
        BigDecimal dutyPaidUsd,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime releasedAt,
        long containerVersion,
        boolean idempotentReplay
) {
}
