-- Maritime Port Customs-Clearance Console Schema (seed=419072)

CREATE TABLE vessels (
    id BIGSERIAL PRIMARY KEY,
    vessel_code VARCHAR(32) NOT NULL UNIQUE,
    vessel_name VARCHAR(120) NOT NULL,
    imo_number VARCHAR(16) NOT NULL UNIQUE,
    berth_code VARCHAR(24) NOT NULL,
    berth_window_start TIMESTAMPTZ NOT NULL,
    berth_window_end TIMESTAMPTZ NOT NULL,
    port_status VARCHAR(32) NOT NULL
);

CREATE TABLE containers (
    id BIGSERIAL PRIMARY KEY,
    container_no VARCHAR(32) NOT NULL UNIQUE,
    bill_of_lading VARCHAR(40) NOT NULL UNIQUE,
    vessel_id BIGINT NOT NULL REFERENCES vessels(id),
    hs_code VARCHAR(16) NOT NULL,
    declared_value_usd NUMERIC(14,2) NOT NULL,
    duty_rate_pct NUMERIC(6,4) NOT NULL,
    duty_amount_usd NUMERIC(14,2) NOT NULL,
    clearance_status VARCHAR(32) NOT NULL,
    berth_pickup_at TIMESTAMPTZ NOT NULL,
    consignee_code VARCHAR(32) NOT NULL,
    version BIGINT NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE customs_holds (
    id BIGSERIAL PRIMARY KEY,
    container_id BIGINT NOT NULL REFERENCES containers(id) ON DELETE CASCADE,
    hold_code VARCHAR(32) NOT NULL,
    severity VARCHAR(16) NOT NULL,
    hold_status VARCHAR(16) NOT NULL,
    reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE customs_releases (
    id BIGSERIAL PRIMARY KEY,
    container_id BIGINT NOT NULL REFERENCES containers(id) ON DELETE CASCADE,
    idempotency_key VARCHAR(128),
    release_code VARCHAR(40) NOT NULL UNIQUE,
    broker_code VARCHAR(40) NOT NULL,
    pickup_slot_at TIMESTAMPTZ NOT NULL,
    duty_paid_usd NUMERIC(14,2) NOT NULL,
    released_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE manifest_uploads (
    id BIGSERIAL PRIMARY KEY,
    vessel_id BIGINT NOT NULL REFERENCES vessels(id),
    manifest_ref VARCHAR(40) NOT NULL UNIQUE,
    filename VARCHAR(160) NOT NULL,
    content_type VARCHAR(80) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    sha256_hex CHAR(64) NOT NULL,
    declarant_code VARCHAR(40) NOT NULL,
    berth_window_at TIMESTAMPTZ NOT NULL,
    total_declared_duty_usd NUMERIC(14,2) NOT NULL,
    uploaded_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_containers_vessel_id ON containers(vessel_id);
CREATE INDEX idx_containers_status ON containers(clearance_status);
CREATE INDEX idx_holds_container_status ON customs_holds(container_id, hold_status);
CREATE INDEX idx_releases_container_id ON customs_releases(container_id);
CREATE INDEX idx_releases_idempotency_key ON customs_releases(idempotency_key);
CREATE INDEX idx_manifests_vessel_id ON manifest_uploads(vessel_id);
