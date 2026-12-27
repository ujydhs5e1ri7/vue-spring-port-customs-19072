<script setup lang="ts">
import type { VesselSummary } from '../types/customs';
import { formatDutyCell } from '../utils/formatters';

defineProps<{
  vessels: VesselSummary[];
}>();
</script>

<template>
  <section class="vessel-grid" data-testid="vessel-summary-bar">
    <article
      v-for="vessel in vessels"
      :key="vessel.id"
      class="vessel-card"
      :data-testid="`vessel-card-${vessel.vesselCode}`"
    >
      <div><strong>{{ vessel.vesselCode }}</strong> ({{ vessel.berthCode }})</div>
      <div>{{ vessel.vesselName }}</div>
      <small>Window: {{ vessel.berthWindowStart }} to {{ vessel.berthWindowEnd }}</small>
      <div>Containers: {{ vessel.containerCount }} | Duty: {{ formatDutyCell(vessel.vesselDutyTotalUsd) }}</div>
    </article>
  </section>
</template>
