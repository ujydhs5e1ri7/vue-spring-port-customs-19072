package port.customs.web;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import port.customs.model.ContainerDto;
import port.customs.model.ContainerPageDto;
import port.customs.model.UpdateBerthWindowRequest;
import port.customs.service.ContainerService;

@RestController
@RequestMapping("/api/v1/containers")
public class ContainerController {

    private final ContainerService containerService;

    public ContainerController(ContainerService containerService) {
        this.containerService = containerService;
    }

    @GetMapping
    public ContainerPageDto listContainers(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(required = false) Long vesselId,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String q) {
        return containerService.listContainers(page, size, vesselId, status, q);
    }

    @GetMapping("/{id}")
    public ResponseEntity<ContainerDto> getContainer(@PathVariable long id) {
        // Baseline defect: omits ETag response header.
        return ResponseEntity.ok(containerService.getContainer(id));
    }

    @PutMapping("/{id}/berth-window")
    public ResponseEntity<ContainerDto> updateBerthWindow(
            @PathVariable long id,
            @RequestBody UpdateBerthWindowRequest request) {
        return ResponseEntity.ok(containerService.updateBerthWindow(id, request));
    }
}
