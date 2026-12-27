import { defineStore } from 'pinia';
import { ref } from 'vue';
import {
  fetchContainers,
  fetchVessels,
} from '../api/containersApi';
import { fetchManifests } from '../api/manifestsApi';
import { fetchReleases } from '../api/releasesApi';
import type {
  LegacyContainerRow,
  ManifestRecord,
  ReleaseRecord,
  VesselSummary,
} from '../types/customs';

export const useCustomsStore = defineStore('customs', () => {
  const vessels = ref<VesselSummary[]>([]);
  const containers = ref<LegacyContainerRow[]>([]);
  const releases = ref<ReleaseRecord[]>([]);
  const manifests = ref<ManifestRecord[]>([]);

  // Baseline defect: 1-based page index sent directly to 0-based Spring endpoint.
  const currentPage = ref<number>(1);
  const pageSize = ref<number>(20);
  const totalElements = ref<number>(0);
  const totalPages = ref<number>(1);

  const selectedVesselId = ref<number | null>(null);
  const selectedStatus = ref<string>('');
  const searchQuery = ref<string>('');
  const loading = ref<boolean>(false);
  const loadError = ref<string>('');

  async function loadVessels(): Promise<void> {
    try {
      vessels.value = await fetchVessels();
    } catch {
      vessels.value = [];
    }
  }

  async function loadContainers(page = currentPage.value): Promise<void> {
    loading.value = true;
    loadError.value = '';
    try {
      const data = await fetchContainers({
        page,
        size: pageSize.value,
        vesselId: selectedVesselId.value,
        status: selectedStatus.value,
        q: searchQuery.value,
      });
      // Baseline defect: reads snake_case properties missing from Spring camelCase response.
      containers.value = Array.isArray(data.items) ? data.items : [];
      totalElements.value = typeof data.total_elements === 'number' ? data.total_elements : 0;
      totalPages.value = typeof data.total_pages === 'number' && data.total_pages > 0
        ? data.total_pages
        : 1;
      currentPage.value = page;
    } catch (err: unknown) {
      loadError.value = err instanceof Error ? err.message : 'Failed to load containers';
      containers.value = [];
      totalElements.value = 0;
    } finally {
      loading.value = false;
    }
  }

  async function loadReleases(): Promise<void> {
    try {
      releases.value = await fetchReleases();
    } catch {
      releases.value = [];
    }
  }

  async function loadManifests(): Promise<void> {
    try {
      manifests.value = await fetchManifests();
    } catch {
      manifests.value = [];
    }
  }

  async function refreshAll(): Promise<void> {
    await Promise.all([loadVessels(), loadContainers(currentPage.value), loadReleases(), loadManifests()]);
  }

  return {
    vessels,
    containers,
    releases,
    manifests,
    currentPage,
    pageSize,
    totalElements,
    totalPages,
    selectedVesselId,
    selectedStatus,
    searchQuery,
    loading,
    loadError,
    loadVessels,
    loadContainers,
    loadReleases,
    loadManifests,
    refreshAll,
  };
});
