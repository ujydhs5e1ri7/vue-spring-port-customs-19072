package port.customs.model;

import java.util.List;

public record ContainerPageDto(
        List<ContainerDto> content,
        int pageIndex,
        int pageSize,
        long totalElements,
        int totalPages
) {
}
