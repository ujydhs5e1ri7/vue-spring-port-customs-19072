package port.customs.model;

import com.fasterxml.jackson.annotation.JsonFormat;
import java.math.BigDecimal;
import java.time.OffsetDateTime;

public record ContainerDto(
        long id,
        String containerNo,
        String billOfLading,
        long vesselId,
        String vesselCode,
        String berthCode,
        String hsCode,
        @JsonFormat(shape = JsonFormat.Shape.STRING)
        BigDecimal declaredValueUsd,
        @JsonFormat(shape = JsonFormat.Shape.STRING)
        BigDecimal dutyRatePct,
        @JsonFormat(shape = JsonFormat.Shape.STRING)
        BigDecimal dutyAmountUsd,
        String clearanceStatus,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime berthPickupAt,
        String consigneeCode,
        int activeHoldCount,
        long version,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime updatedAt
) {
}
