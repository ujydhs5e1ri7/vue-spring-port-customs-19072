package port.customs.web;

import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import port.customs.model.ManifestUploadDto;
import port.customs.service.ManifestService;

@RestController
@RequestMapping("/api/v1/manifests")
public class ManifestController {

    private final ManifestService manifestService;

    public ManifestController(ManifestService manifestService) {
        this.manifestService = manifestService;
    }

    @GetMapping
    public List<ManifestUploadDto> listManifests() {
        return manifestService.listManifests();
    }

    @PostMapping(consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<ManifestUploadDto> uploadManifest(
            // Baseline defect: expects part name "manifestFile" instead of contract part "file".
            @RequestParam("manifestFile") MultipartFile file,
            @RequestParam(value = "vesselId", required = false) Long vesselId,
            @RequestParam(value = "manifestRef", required = false) String manifestRef,
            @RequestParam(value = "declarantCode", required = false) String declarantCode,
            @RequestParam(value = "berthWindowAt", required = false) String berthWindowAt,
            @RequestParam(value = "totalDeclaredDutyUsd", required = false) String totalDeclaredDutyUsd) {
        ManifestUploadDto uploaded = manifestService.uploadManifest(
                file, vesselId, manifestRef, declarantCode, berthWindowAt, totalDeclaredDutyUsd);
        return ResponseEntity.status(HttpStatus.CREATED).body(uploaded);
    }
}
