<script setup lang="ts">
import { computed } from 'vue';
import { useCustomsStore } from '../stores/customsStore';
import type { LegacyContainerRow } from '../types/customs';
import { computeDutyTotalDisplay, formatDutyCell } from '../utils/formatters';

const emit = defineEmits<{
  (e: 'edit-berth', row: LegacyContainerRow): void;
  (e: 'open-release', row: LegacyContainerRow): void;
}>();

const store = useCustomsStore();

const pageDutyTotal = computed(() =>
  computeDutyTotalDisplay(store.containers.map((row) => row.duty_amount_usd)),
);

function onApplyFilters(): void {
  void store.loadContainers(1);
}

function goPrev(): void {
  if (store.currentPage > 1) {
    void store.loadContainers(store.currentPage - 1);
  }
}

function goNext(): void {
  if (store.currentPage < store.totalPages) {
    void store.loadContainers(store.currentPage + 1);
  }
}
</script>

<template>
  <section class="card">
    <div class="toolbar">
      <span>
        Total Containers:
        <strong data-testid="container-total">{{ store.totalElements }}</strong>
      </span>
      <span>
        Page Duty Total:
        <strong data-testid="page-duty-total">{{ pageDutyTotal }}</strong>
      </span>
      <select
        v-model="store.selectedVesselId"
        data-testid="filter-vessel"
        @change="onApplyFilters"
      >
        <option :value="null">All Vessels</option>
        <option v-for="v in store.vessels" :key="v.id" :value="v.id">
          {{ v.vesselCode }} ({{ v.berthCode }})
        </option>
      </select>
      <select
        v-model="store.selectedStatus"
        data-testid="filter-status"
        @change="onApplyFilters"
      >
        <option value="">All Statuses</option>
        <option value="CLEARED">CLEARED</option>
        <option value="PENDING_REVIEW">PENDING_REVIEW</option>
        <option value="CUSTOMS_HOLD">CUSTOMS_HOLD</option>
        <option value="RELEASED">RELEASED</option>
      </select>
      <input
        v-model="store.searchQuery"
        type="text"
        placeholder="Search container / BoL / HS"
        data-testid="container-search"
        @keyup.enter="onApplyFilters"
      />
      <button class="btn" type="button" data-testid="container-search-btn" @click="onApplyFilters">
        Filter
      </button>
    </div>

    <div v-if="store.loadError" class="banner-error" data-testid="containers-load-error">
      {{ store.loadError }}
    </div>

    <table class="data-table">
      <thead>
        <tr>
          <th>ID</th>
          <th>Container</th>
          <th>Vessel</th>
          <th>HS Code</th>
          <th>Duty (USD)</th>
          <th>Status</th>
          <th>Berth Pickup (UTC)</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="row in store.containers"
          :key="row.id"
          :data-testid="`container-row-${row.id}`"
        >
          <td>{{ row.id }}</td>
          <td :data-testid="`container-no-${row.id}`">{{ row.container_no }}</td>
          <td>{{ row.vessel_code }}</td>
          <td>{{ row.hs_code }}</td>
          <td :data-testid="`container-duty-${row.id}`">{{ formatDutyCell(row.duty_amount_usd) }}</td>
          <td :data-testid="`container-status-${row.id}`">
            <span :class="`badge badge-${row.clearance_status}`">{{ row.clearance_status }}</span>
          </td>
          <td :data-testid="`container-pickup-${row.id}`">{{ row.berth_pickup_at }}</td>
          <td>
            <button
              class="btn secondary"
              type="button"
              :data-testid="`edit-berth-btn-${row.id}`"
              @click="emit('edit-berth', row)"
            >
              Berth Slot
            </button>
            <button
              class="btn"
              type="button"
              :data-testid="`release-btn-${row.id}`"
              @click="emit('open-release', row)"
            >
              Release
            </button>
          </td>
        </tr>
      </tbody>
    </table>

    <div class="pager">
      <button
        class="btn secondary"
        type="button"
        data-testid="page-prev"
        :disabled="store.currentPage <= 1"
        @click="goPrev"
      >
        Previous
      </button>
      <span data-testid="page-indicator">
        Page {{ store.currentPage }} of {{ store.totalPages }}
      </span>
      <button
        class="btn secondary"
        type="button"
        data-testid="page-next"
        :disabled="store.currentPage >= store.totalPages"
        @click="goNext"
      >
        Next
      </button>
    </div>
  </section>
</template>
