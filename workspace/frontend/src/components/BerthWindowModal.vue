<script setup lang="ts">
import { ref, watch } from 'vue';
import { updateContainerBerthWindow } from '../api/containersApi';
import type { LegacyContainerRow } from '../types/customs';
import { formatUtcForInput, serializeDatetimeInput } from '../utils/formatters';

const props = defineProps<{
  container: LegacyContainerRow | null;
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'saved'): void;
}>();

const pickupInput = ref<string>('');
const fieldError = ref<string>('');
const generalError = ref<string>('');
const saving = ref<boolean>(false);

watch(
  () => props.container,
  (val) => {
    pickupInput.value = val ? formatUtcForInput(val.berth_pickup_at) : '';
    fieldError.value = '';
    generalError.value = '';
  },
  { immediate: true },
);

async function saveBerthWindow(): Promise<void> {
  if (!props.container) {
    return;
  }
  saving.value = true;
  fieldError.value = '';
  generalError.value = '';
  try {
    await updateContainerBerthWindow(
      props.container.id,
      serializeDatetimeInput(pickupInput.value),
    );
    emit('saved');
    emit('close');
  } catch (err: unknown) {
    generalError.value = err instanceof Error ? err.message : 'Failed to update berth window';
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <div v-if="container" class="modal-backdrop" data-testid="berth-modal">
    <div class="modal-box">
      <h3>Update Berth Pickup Slot ({{ container.container_no }})</h3>
      <div v-if="generalError" class="banner-error" data-testid="berth-general-error">
        {{ generalError }}
      </div>
      <div class="field">
        <label for="berth-pickup">Berth Pickup Slot (UTC)</label>
        <input
          id="berth-pickup"
          v-model="pickupInput"
          type="datetime-local"
          data-testid="berth-pickup-input"
        />
        <span v-if="fieldError" class="field-error" data-testid="berth-error-berthPickupAt">
          {{ fieldError }}
        </span>
      </div>
      <div class="actions-row">
        <button class="btn secondary" type="button" data-testid="berth-cancel-btn" @click="emit('close')">
          Cancel
        </button>
        <button class="btn" type="button" data-testid="berth-save-btn" :disabled="saving" @click="saveBerthWindow">
          Save Slot
        </button>
      </div>
    </div>
  </div>
</template>
