package port.customs.web;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import port.customs.model.VesselDto;
import port.customs.repository.VesselRepository;

@RestController
@RequestMapping("/api/v1/vessels")
public class VesselController {

    private final VesselRepository vesselRepository;

    public VesselController(VesselRepository vesselRepository) {
        this.vesselRepository = vesselRepository;
    }

    @GetMapping
    public List<VesselDto> listVessels() {
        return vesselRepository.findAll();
    }
}
