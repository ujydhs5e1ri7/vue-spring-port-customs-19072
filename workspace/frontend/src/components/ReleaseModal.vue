<script setup lang="ts">
import { ref, watch } from 'vue';
import { fetchContainerById } from '../api/containersApi';
import { submitRelease } from '../api/releasesApi';
import type { LegacyContainerRow } from '../types/customs';
import { formatUtcForInput, serializeDatetimeInput } from '../utils/formatters';

const props = defineProps<{
  container: LegacyContainerRow | null;
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'released', releaseCode: string): void;
}>();

const currentEtag = ref<string>('none');
const currentStatus = ref<string>('');
const brokerCode = ref<string>('BRK-PORT-09');
const pickupSlot = ref<string>('');
const conflictMessage = ref<string>('');
const generalError = ref<string>('');
const fieldErrors = ref<Record<string, string>>({});
const submitting = ref<boolean>(false);

async function loadLatest(id: number): Promise<void> {
  conflictMessage.value = '';
  generalError.value = '';
  fieldErrors.value = {};
  try {
    const res = await fetchContainerById(id);
    currentEtag.value = res.etag ?? 'none';
    currentStatus.value = res.container.clearance_status ?? '';
    pickupSlot.value = formatUtcForInput(res.container.berth_pickup_at);
  } catch (err: unknown) {
    generalError.value = err instanceof Error ? err.message : 'Unable to refresh container';
  }
}

watch(
  () => props.container,
  (val) => {
    if (val) {
      brokerCode.value = 'BRK-PORT-09';
      void loadLatest(val.id);
    }
  },
  { immediate: true },
);

async function onSubmitRelease(): Promise<void> {
  if (!props.container) {
    return;
  }
  submitting.value = true;
  generalError.value = '';
  try {
    const res = await submitRelease({
      containerId: props.container.id,
      brokerCode: brokerCode.value,
      pickupSlotAt: serializeDatetimeInput(pickupSlot.value),
    });
    emit('released', res.releaseCode);
    emit('close');
  } catch (err: unknown) {
    generalError.value = err instanceof Error ? err.message : 'Release request failed';
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div v-if="container" class="modal-backdrop" data-testid="release-modal">
    <div class="modal-box">
      <h3>Release Container ({{ container.container_no }})</h3>
      <div>
        Current ETag: <strong data-testid="release-current-etag">{{ currentEtag }}</strong>
        | Status: <strong data-testid="release-current-status">{{ currentStatus }}</strong>
      </div>

      <div v-if="conflictMessage" class="banner-error" data-testid="release-conflict-banner">
        <div>{{ conflictMessage }}</div>
        <button
          class="btn secondary"
          type="button"
          data-testid="release-reload-btn"
          @click="loadLatest(container.id)"
        >
          Reload Latest
        </button>
      </div>

      <div v-if="generalError" class="banner-error" data-testid="release-general-error">
        {{ generalError }}
      </div>

      <div class="field">
        <label for="release-broker">Customs Broker Code</label>
        <input
          id="release-broker"
          v-model="brokerCode"
          type="text"
          data-testid="release-broker-input"
        />
        <span v-if="fieldErrors.brokerCode" class="field-error" data-testid="release-error-brokerCode">
          {{ fieldErrors.brokerCode }}
        </span>
      </div>

      <div class="field">
        <label for="release-pickup">Gate Pickup Slot (UTC)</label>
        <input
          id="release-pickup"
          v-model="pickupSlot"
          type="datetime-local"
          data-testid="release-pickup-input"
        />
        <span v-if="fieldErrors.pickupSlotAt" class="field-error" data-testid="release-error-pickupSlotAt">
          {{ fieldErrors.pickupSlotAt }}
        </span>
      </div>

      <div class="actions-row">
        <button class="btn secondary" type="button" data-testid="release-cancel-btn" @click="emit('close')">
          Cancel
        </button>
        <button
          class="btn"
          type="button"
          data-testid="release-submit-btn"
          :disabled="submitting"
          @click="onSubmitRelease"
        >
          Confirm Release
        </button>
      </div>
    </div>
  </div>
</template>
