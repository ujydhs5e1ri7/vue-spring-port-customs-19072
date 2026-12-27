package port.customs.service;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import port.customs.error.NotFoundException;
import port.customs.model.ContainerDto;
import port.customs.model.CreateReleaseRequest;
import port.customs.model.ReleaseDto;
import port.customs.repository.ContainerRepository;
import port.customs.repository.ReleaseRepository;

@Service
public class ReleaseService {

    private final ContainerRepository containerRepository;
    private final ReleaseRepository releaseRepository;

    public ReleaseService(
            ContainerRepository containerRepository,
            ReleaseRepository releaseRepository) {
        this.containerRepository = containerRepository;
        this.releaseRepository = releaseRepository;
    }

    public List<ReleaseDto> listReleases() {
        return releaseRepository.findAll();
    }

    @Transactional
    public ReleaseDto createRelease(
            CreateReleaseRequest request,
            String idempotencyKey,
            String ifMatchHeader) {
        // Baseline defect: ignores Idempotency-Key, If-Match, and active holds,
        // permitting duplicate releases on double-click or concurrent retries.
        long containerId = request.containerId() != null ? request.containerId() : -1L;
        ContainerDto container = containerRepository.findById(containerId)
                .orElseThrow(() -> new NotFoundException("Container not found: " + containerId));
        OffsetDateTime pickup = request.pickupSlotAt() != null
                ? request.pickupSlotAt().withOffsetSameInstant(ZoneOffset.UTC)
                : container.berthPickupAt();
        String broker = request.brokerCode() != null ? request.brokerCode().trim() : "UNKNOWN";
        String releaseCode = "REL-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase();

        containerRepository.markReleasedUnchecked(containerId, pickup);
        long id = releaseRepository.insertRelease(
                containerId,
                idempotencyKey,
                releaseCode,
                broker,
                pickup,
                container.dutyAmountUsd());
        return releaseRepository.findById(id, false)
                .orElseThrow(() -> new NotFoundException("Release not found: " + id));
    }
}
