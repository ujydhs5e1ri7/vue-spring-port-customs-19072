package port.customs.error;

import java.util.List;

public class DomainValidationException extends RuntimeException {
    private static final long serialVersionUID = 1L;

    private final transient List<FieldViolation> fieldErrors;

    public DomainValidationException(String detail, List<FieldViolation> fieldErrors) {
        super(detail);
        this.fieldErrors = List.copyOf(fieldErrors);
    }

    public List<FieldViolation> getFieldErrors() {
        return fieldErrors;
    }
}
