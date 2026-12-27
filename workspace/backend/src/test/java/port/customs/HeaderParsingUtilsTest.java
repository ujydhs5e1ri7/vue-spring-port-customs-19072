package port.customs;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.Test;
import port.customs.service.HeaderParsingUtils;

class HeaderParsingUtilsTest {

    @Test
    void parsesStrongWeakAndBareIfMatchTokens() {
        assertEquals(3L, HeaderParsingUtils.parseIfMatchVersion("\"3\"").orElseThrow());
        assertEquals(4L, HeaderParsingUtils.parseIfMatchVersion("W/\"4\"").orElseThrow());
        assertEquals(7L, HeaderParsingUtils.parseIfMatchVersion("7").orElseThrow());
        assertTrue(HeaderParsingUtils.parseIfMatchVersion("").isEmpty());
        assertTrue(HeaderParsingUtils.parseIfMatchVersion("invalid").isEmpty());
    }

    @Test
    void formatsStrongEtagAndSha256() {
        assertEquals("\"5\"", HeaderParsingUtils.strongEtag(5L));
        String digest = HeaderParsingUtils.sha256Hex("seed=419072".getBytes(StandardCharsets.UTF_8));
        assertEquals(64, digest.length());
    }
}
