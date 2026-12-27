import { httpClient } from './httpClient';
import type {
  LegacyContainerPage,
  LegacyContainerRow,
  VesselSummary,
} from '../types/customs';

export interface ContainerQueryParams {
  page: number;
  size: number;
  vesselId?: number | null;
  status?: string;
  q?: string;
}

export interface ContainerWithEtag {
  container: LegacyContainerRow;
  etag: string | null;
}

export async function fetchVessels(): Promise<VesselSummary[]> {
  const response = await httpClient.get<VesselSummary[]>('/api/v1/vessels');
  return response.data;
}

export async function fetchContainers(
  params: ContainerQueryParams,
): Promise<LegacyContainerPage> {
  // Baseline defect: forwards 1-based page directly to 0-based Spring endpoint
  // and expects snake_case {items, total_elements} payload.
  const query: Record<string, string | number> = {
    page: params.page,
    size: params.size,
  };
  if (params.vesselId) {
    query.vesselId = params.vesselId;
  }
  if (params.status) {
    query.status = params.status;
  }
  if (params.q && params.q.trim()) {
    query.q = params.q.trim();
  }
  const response = await httpClient.get<LegacyContainerPage>('/api/v1/containers', {
    params: query,
  });
  return response.data;
}

export async function fetchContainerById(id: number): Promise<ContainerWithEtag> {
  const response = await httpClient.get<LegacyContainerRow>(`/api/v1/containers/${id}`);
  return {
    container: response.data,
    etag: null,
  };
}

export async function updateContainerBerthWindow(
  id: number,
  berthPickupAt: string,
): Promise<LegacyContainerRow> {
  const response = await httpClient.put<LegacyContainerRow>(
    `/api/v1/containers/${id}/berth-window`,
    { berthPickupAt },
  );
  return response.data;
}
