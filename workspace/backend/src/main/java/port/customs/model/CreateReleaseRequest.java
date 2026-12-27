package port.customs.model;

import java.time.OffsetDateTime;

public record CreateReleaseRequest(
        Long containerId,
        String brokerCode,
        OffsetDateTime pickupSlotAt
) {
}
