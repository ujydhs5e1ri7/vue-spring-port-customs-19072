package port.customs.service;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import port.customs.error.NotFoundException;
import port.customs.model.ContainerDto;
import port.customs.model.ContainerPageDto;
import port.customs.model.UpdateBerthWindowRequest;
import port.customs.repository.ContainerRepository;

@Service
public class ContainerService {

    private final ContainerRepository containerRepository;

    public ContainerService(ContainerRepository containerRepository) {
        this.containerRepository = containerRepository;
    }

    public ContainerPageDto listContainers(
            int page, int size, Long vesselId, String status, String query) {
        int safePage = Math.max(page, 0);
        int safeSize = Math.min(Math.max(size, 1), 100);
        long total = containerRepository.countFiltered(vesselId, status, query);
        List<ContainerDto> rows = containerRepository.findPage(
                safePage, safeSize, vesselId, status, query);
        int totalPages = (int) Math.ceil((double) total / safeSize);
        return new ContainerPageDto(rows, safePage, safeSize, total, totalPages);
    }

    public ContainerDto getContainer(long containerId) {
        return containerRepository.findById(containerId)
                .orElseThrow(() -> new NotFoundException("Container not found: " + containerId));
    }

    @Transactional
    public ContainerDto updateBerthWindow(long containerId, UpdateBerthWindowRequest request) {
        ContainerDto existing = getContainer(containerId);
        // Baseline defect: omits vessel berth-window bounds check and UTC normalization guard.
        OffsetDateTime target = request.berthPickupAt() != null
                ? request.berthPickupAt().withOffsetSameInstant(ZoneOffset.UTC)
                : existing.berthPickupAt();
        containerRepository.updateBerthPickupUnchecked(containerId, target);
        return getContainer(containerId);
    }
}
