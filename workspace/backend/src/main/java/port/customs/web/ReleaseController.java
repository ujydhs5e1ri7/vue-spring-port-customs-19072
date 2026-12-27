package port.customs.web;

import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import port.customs.model.CreateReleaseRequest;
import port.customs.model.ReleaseDto;
import port.customs.service.ReleaseService;

@RestController
@RequestMapping("/api/v1/releases")
public class ReleaseController {

    private final ReleaseService releaseService;

    public ReleaseController(ReleaseService releaseService) {
        this.releaseService = releaseService;
    }

    @GetMapping
    public List<ReleaseDto> listReleases() {
        return releaseService.listReleases();
    }

    @PostMapping
    public ResponseEntity<ReleaseDto> createRelease(
            @RequestBody CreateReleaseRequest request,
            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
            @RequestHeader(value = "If-Match", required = false) String ifMatch) {
        // Baseline defect: does not attach ETag or Idempotency-Key response headers.
        ReleaseDto created = releaseService.createRelease(request, idempotencyKey, ifMatch);
        return ResponseEntity.status(HttpStatus.CREATED).body(created);
    }
}
