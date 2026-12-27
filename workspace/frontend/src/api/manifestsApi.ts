import { httpClient } from './httpClient';
import type { ManifestRecord } from '../types/customs';

export interface UploadManifestPayload {
  file: File | null;
  vesselId: number;
  manifestRef: string;
  declarantCode: string;
  berthWindowAt: string;
  totalDeclaredDutyUsd: string;
}

export async function fetchManifests(): Promise<ManifestRecord[]> {
  const response = await httpClient.get<ManifestRecord[]>('/api/v1/manifests');
  return response.data;
}

export async function uploadManifest(payload: UploadManifestPayload): Promise<ManifestRecord> {
  // Baseline defect: posts application/json instead of multipart/form-data FormData.
  const response = await httpClient.post<ManifestRecord>('/api/v1/manifests', {
    vesselId: payload.vesselId,
    manifestRef: payload.manifestRef,
    declarantCode: payload.declarantCode,
    berthWindowAt: payload.berthWindowAt,
    totalDeclaredDutyUsd: payload.totalDeclaredDutyUsd,
    filename: payload.file ? payload.file.name : '',
  });
  return response.data;
}
