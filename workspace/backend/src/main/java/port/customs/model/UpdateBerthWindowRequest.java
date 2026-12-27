package port.customs.model;

import java.time.OffsetDateTime;

public record UpdateBerthWindowRequest(
        OffsetDateTime berthPickupAt
) {
}
