import { httpClient } from './httpClient';
import type { ReleaseRecord } from '../types/customs';

export interface SubmitReleaseParams {
  containerId: number;
  brokerCode: string;
  pickupSlotAt: string;
  idempotencyKey?: string;
  ifMatch?: string | null;
}

export async function fetchReleases(): Promise<ReleaseRecord[]> {
  const response = await httpClient.get<ReleaseRecord[]>('/api/v1/releases');
  return response.data;
}

export async function submitRelease(params: SubmitReleaseParams): Promise<ReleaseRecord> {
  // Baseline defect: omits Idempotency-Key and If-Match headers completely.
  const response = await httpClient.post<ReleaseRecord>('/api/v1/releases', {
    containerId: params.containerId,
    brokerCode: params.brokerCode,
    pickupSlotAt: params.pickupSlotAt,
  });
  return response.data;
}
