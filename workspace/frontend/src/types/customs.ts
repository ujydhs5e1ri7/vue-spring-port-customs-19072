export interface VesselSummary {
  id: number;
  vesselCode: string;
  vesselName: string;
  imoNumber: string;
  berthCode: string;
  berthWindowStart: string;
  berthWindowEnd: string;
  portStatus: string;
  containerCount: number;
  vesselDutyTotalUsd: string | number;
}

// Baseline defect: Pinia/frontend models expect snake_case keys while Spring emits camelCase.
export interface LegacyContainerRow {
  id: number;
  container_no: string;
  bill_of_lading: string;
  vessel_id: number;
  vessel_code: string;
  berth_code: string;
  hs_code: string;
  declared_value_usd: string | number;
  duty_rate_pct: string | number;
  duty_amount_usd: string | number;
  clearance_status: string;
  berth_pickup_at: string;
  consignee_code: string;
  active_hold_count: number;
  version: number;
  updated_at: string;
}

export interface LegacyContainerPage {
  items: LegacyContainerRow[];
  page_index: number;
  page_size: number;
  total_elements: number;
  total_pages: number;
}

export interface ReleaseRecord {
  id: number;
  containerId: number;
  containerNo: string;
  idempotencyKey: string | null;
  releaseCode: string;
  brokerCode: string;
  pickupSlotAt: string;
  dutyPaidUsd: string | number;
  releasedAt: string;
  containerVersion: number;
  idempotentReplay: boolean;
}

export interface ManifestRecord {
  id: number;
  vesselId: number;
  vesselCode: string;
  manifestRef: string;
  filename: string;
  contentType: string;
  fileSizeBytes: number;
  sha256Hex: string;
  declarantCode: string;
  berthWindowAt: string;
  totalDeclaredDutyUsd: string | number;
  uploadedAt: string;
}

export interface ProblemFieldError {
  field: string;
  message: string;
}

export interface ProblemDetailPayload {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  instance?: string;
  fieldErrors?: ProblemFieldError[];
  currentVersion?: number;
  currentStatus?: string;
}
