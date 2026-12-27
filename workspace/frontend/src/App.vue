<script setup lang="ts">
import { onMounted, ref } from 'vue';
import BerthWindowModal from './components/BerthWindowModal.vue';
import ContainerTable from './components/ContainerTable.vue';
import ManifestUploadPanel from './components/ManifestUploadPanel.vue';
import ReleaseModal from './components/ReleaseModal.vue';
import VesselSummaryBar from './components/VesselSummaryBar.vue';
import { useCustomsStore } from './stores/customsStore';
import type { LegacyContainerRow } from './types/customs';
import { formatDutyCell } from './utils/formatters';

const store = useCustomsStore();
const activeTab = ref<'containers' | 'manifests' | 'releases'>('containers');
const berthTarget = ref<LegacyContainerRow | null>(null);
const releaseTarget = ref<LegacyContainerRow | null>(null);
const lastReleaseBanner = ref<string>('');

onMounted(() => {
  void store.refreshAll();
});

async function onBerthSaved(): Promise<void> {
  await store.loadContainers(store.currentPage);
}

async function onReleased(releaseCode: string): Promise<void> {
  lastReleaseBanner.value = `Container released under ${releaseCode}`;
  await Promise.all([store.loadContainers(store.currentPage), store.loadReleases()]);
}
</script>

<template>
  <main class="app-shell">
    <header class="header-bar">
      <h1>Maritime Port Customs-Clearance Console</h1>
      <span>Seed 419072 | Port Operations</span>
    </header>

    <VesselSummaryBar :vessels="store.vessels" />

    <div v-if="lastReleaseBanner" class="banner-success" data-testid="release-success-banner">
      {{ lastReleaseBanner }}
    </div>

    <nav class="tabs">
      <button
        type="button"
        class="tab-btn"
        :class="{ active: activeTab === 'containers' }"
        data-testid="tab-containers"
        @click="activeTab = 'containers'"
      >
        Containers
      </button>
      <button
        type="button"
        class="tab-btn"
        :class="{ active: activeTab === 'manifests' }"
        data-testid="tab-manifests"
        @click="activeTab = 'manifests'"
      >
        Manifest Upload
      </button>
      <button
        type="button"
        class="tab-btn"
        :class="{ active: activeTab === 'releases' }"
        data-testid="tab-releases"
        @click="activeTab = 'releases'"
      >
        Releases ({{ store.releases.length }})
      </button>
    </nav>

    <ContainerTable
      v-if="activeTab === 'containers'"
      @edit-berth="(row) => (berthTarget = row)"
      @open-release="(row) => (releaseTarget = row)"
    />

    <ManifestUploadPanel v-else-if="activeTab === 'manifests'" />

    <section v-else class="card" data-testid="releases-panel">
      <h3>Customs Release Ledger</h3>
      <table class="data-table">
        <thead>
          <tr>
            <th>Release Code</th>
            <th>Container</th>
            <th>Broker</th>
            <th>Duty Paid</th>
            <th>Pickup Slot (UTC)</th>
            <th>Idempotency Key</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="rel in store.releases"
            :key="rel.id"
            :data-testid="`release-row-${rel.releaseCode}`"
          >
            <td>{{ rel.releaseCode }}</td>
            <td>{{ rel.containerNo }}</td>
            <td>{{ rel.brokerCode }}</td>
            <td>{{ formatDutyCell(rel.dutyPaidUsd) }}</td>
            <td>{{ rel.pickupSlotAt }}</td>
            <td><code>{{ rel.idempotencyKey ?? '' }}</code></td>
          </tr>
        </tbody>
      </table>
    </section>

    <BerthWindowModal
      :container="berthTarget"
      @close="berthTarget = null"
      @saved="onBerthSaved"
    />

    <ReleaseModal
      :container="releaseTarget"
      @close="releaseTarget = null"
      @released="onReleased"
    />
  </main>
</template>
