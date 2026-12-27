package port.customs.service;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.OptionalLong;

public final class HeaderParsingUtils {

    private HeaderParsingUtils() {
    }

    public static String strongEtag(long version) {
        return "\"" + version + "\"";
    }

    public static OptionalLong parseIfMatchVersion(String headerValue) {
        if (headerValue == null || headerValue.isBlank()) {
            return OptionalLong.empty();
        }
        String trimmed = headerValue.trim();
        if (trimmed.startsWith("W/")) {
            trimmed = trimmed.substring(2).trim();
        }
        if (trimmed.length() >= 2 && trimmed.startsWith("\"") && trimmed.endsWith("\"")) {
            trimmed = trimmed.substring(1, trimmed.length() - 1).trim();
        }
        if (trimmed.isEmpty()) {
            return OptionalLong.empty();
        }
        try {
            long parsed = Long.parseLong(trimmed);
            return parsed > 0 ? OptionalLong.of(parsed) : OptionalLong.empty();
        } catch (NumberFormatException ex) {
            return OptionalLong.empty();
        }
    }

    public static String sha256Hex(byte[] payload) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(md.digest(payload));
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException("SHA-256 unavailable", ex);
        }
    }
}
