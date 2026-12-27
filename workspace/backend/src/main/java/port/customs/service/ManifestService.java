package port.customs.service;

import java.io.IOException;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;
import port.customs.error.DomainValidationException;
import port.customs.error.FieldViolation;
import port.customs.error.NotFoundException;
import port.customs.model.ManifestUploadDto;
import port.customs.repository.ManifestRepository;

@Service
public class ManifestService {

    private final ManifestRepository manifestRepository;

    public ManifestService(ManifestRepository manifestRepository) {
        this.manifestRepository = manifestRepository;
    }

    public List<ManifestUploadDto> listManifests() {
        return manifestRepository.findAll();
    }

    @Transactional
    public ManifestUploadDto uploadManifest(
            MultipartFile file,
            Long vesselId,
            String manifestRef,
            String declarantCode,
            String berthWindowAtRaw,
            String totalDeclaredDutyRaw) {
        // Baseline defect: minimal validation, omits PDF magic-byte check, berth-window check,
        // and relies on broken 400 error handler instead of RFC-7807 422 fieldErrors[].
        if (file == null || file.isEmpty()) {
            throw new DomainValidationException(
                    "Manifest file is required.",
                    List.of(new FieldViolation("file", "Manifest file is required.")));
        }
        byte[] bytes;
        try {
            bytes = file.getBytes();
        } catch (IOException ex) {
            throw new DomainValidationException(
                    "Unable to read manifest payload.",
                    List.of(new FieldViolation("file", "Unable to read uploaded file.")));
        }
        long targetVessel = vesselId != null ? vesselId : 1L;
        OffsetDateTime berthAt = OffsetDateTime.parse(berthWindowAtRaw)
                .withOffsetSameInstant(ZoneOffset.UTC);
        BigDecimal duty = new BigDecimal(totalDeclaredDutyRaw).setScale(2, RoundingMode.HALF_UP);
        String filename = file.getOriginalFilename() != null
                ? file.getOriginalFilename() : "manifest.pdf";
        String contentType = file.getContentType() != null
                ? file.getContentType() : "application/pdf";

        long id = manifestRepository.insertManifest(
                targetVessel,
                manifestRef.trim(),
                filename,
                contentType,
                bytes.length,
                HeaderParsingUtils.sha256Hex(bytes),
                declarantCode.trim(),
                berthAt,
                duty);
        return manifestRepository.findById(id)
                .orElseThrow(() -> new NotFoundException("Manifest not found: " + id));
    }
}
