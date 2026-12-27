package port.customs.error;

public class ConflictException extends RuntimeException {
    private static final long serialVersionUID = 1L;

    private final Long currentVersion;
    private final String currentStatus;

    public ConflictException(String detail, Long currentVersion, String currentStatus) {
        super(detail);
        this.currentVersion = currentVersion;
        this.currentStatus = currentStatus;
    }

    public Long getCurrentVersion() {
        return currentVersion;
    }

    public String getCurrentStatus() {
        return currentStatus;
    }
}
