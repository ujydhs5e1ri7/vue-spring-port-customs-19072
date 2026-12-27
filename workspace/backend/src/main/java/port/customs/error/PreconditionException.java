package port.customs.error;

import org.springframework.http.HttpStatus;

public class PreconditionException extends RuntimeException {
    private static final long serialVersionUID = 1L;

    private final HttpStatus status;

    public PreconditionException(HttpStatus status, String detail) {
        super(detail);
        this.status = status;
    }

    public HttpStatus getStatus() {
        return status;
    }
}
