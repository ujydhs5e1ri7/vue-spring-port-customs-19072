package port.customs.model;

import com.fasterxml.jackson.annotation.JsonFormat;
import java.math.BigDecimal;
import java.time.OffsetDateTime;

public record VesselDto(
        long id,
        String vesselCode,
        String vesselName,
        String imoNumber,
        String berthCode,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime berthWindowStart,
        @JsonFormat(shape = JsonFormat.Shape.STRING, pattern = "yyyy-MM-dd'T'HH:mm:ssXXX", timezone = "UTC")
        OffsetDateTime berthWindowEnd,
        String portStatus,
        int containerCount,
        @JsonFormat(shape = JsonFormat.Shape.STRING)
        BigDecimal vesselDutyTotalUsd
) {
}
