<script setup lang="ts">
import { ref } from 'vue';
import { uploadManifest } from '../api/manifestsApi';
import { useCustomsStore } from '../stores/customsStore';
import { formatDutyCell, serializeDatetimeInput } from '../utils/formatters';

const store = useCustomsStore();

const vesselId = ref<number>(1);
const manifestRef = ref<string>('');
const declarantCode = ref<string>('DEC-PORT-09');
const berthWindowAt = ref<string>('2026-10-12T10:00');
const totalDeclaredDutyUsd = ref<string>('1250.50');
const selectedFile = ref<File | null>(null);

const uploadResult = ref<string>('');
const generalError = ref<string>('');
const fieldErrors = ref<Record<string, string>>({});
const uploading = ref<boolean>(false);

function onFileSelected(event: Event): void {
  const input = event.target as HTMLInputElement;
  selectedFile.value = input.files && input.files.length > 0 ? input.files[0] : null;
}

async function onUpload(): Promise<void> {
  uploading.value = true;
  uploadResult.value = '';
  generalError.value = '';
  fieldErrors.value = {};
  try {
    const created = await uploadManifest({
      file: selectedFile.value,
      vesselId: vesselId.value,
      manifestRef: manifestRef.value,
      declarantCode: declarantCode.value,
      berthWindowAt: serializeDatetimeInput(berthWindowAt.value),
      totalDeclaredDutyUsd: totalDeclaredDutyUsd.value,
    });
    uploadResult.value = `Uploaded ${created.manifestRef} (SHA-256: ${created.sha256Hex})`;
    await store.loadManifests();
  } catch (err: unknown) {
    // Baseline defect: ignores RFC-7807 fieldErrors[] array, leaving inline errors blank.
    generalError.value = err instanceof Error ? err.message : 'Manifest upload failed';
  } finally {
    uploading.value = false;
  }
}
</script>

<template>
  <section class="card">
    <h3>Vessel Manifest PDF Upload</h3>

    <div v-if="uploadResult" class="banner-success" data-testid="manifest-upload-result">
      {{ uploadResult }}
    </div>
    <div v-if="generalError" class="banner-error" data-testid="manifest-general-error">
      {{ generalError }}
    </div>

    <div class="form-grid">
      <div class="field">
        <label for="m-vessel">Vessel</label>
        <select id="m-vessel" v-model.number="vesselId" data-testid="manifest-vessel-select">
          <option v-for="v in store.vessels" :key="v.id" :value="v.id">
            {{ v.vesselCode }} ({{ v.berthCode }})
          </option>
        </select>
        <span v-if="fieldErrors.vesselId" class="field-error" data-testid="manifest-error-vesselId">
          {{ fieldErrors.vesselId }}
        </span>
      </div>

      <div class="field">
        <label for="m-ref">Manifest Reference</label>
        <input id="m-ref" v-model="manifestRef" type="text" placeholder="MAN-419072-99" data-testid="manifest-ref-input" />
        <span v-if="fieldErrors.manifestRef" class="field-error" data-testid="manifest-error-manifestRef">
          {{ fieldErrors.manifestRef }}
        </span>
      </div>

      <div class="field">
        <label for="m-declarant">Declarant Code</label>
        <input id="m-declarant" v-model="declarantCode" type="text" data-testid="manifest-declarant-input" />
        <span v-if="fieldErrors.declarantCode" class="field-error" data-testid="manifest-error-declarantCode">
          {{ fieldErrors.declarantCode }}
        </span>
      </div>

      <div class="field">
        <label for="m-berth">Berth Window (UTC)</label>
        <input id="m-berth" v-model="berthWindowAt" type="datetime-local" data-testid="manifest-berth-input" />
        <span v-if="fieldErrors.berthWindowAt" class="field-error" data-testid="manifest-error-berthWindowAt">
          {{ fieldErrors.berthWindowAt }}
        </span>
      </div>

      <div class="field">
        <label for="m-duty">Total Declared Duty (USD)</label>
        <input id="m-duty" v-model="totalDeclaredDutyUsd" type="text" data-testid="manifest-duty-input" />
        <span v-if="fieldErrors.totalDeclaredDutyUsd" class="field-error" data-testid="manifest-error-totalDeclaredDutyUsd">
          {{ fieldErrors.totalDeclaredDutyUsd }}
        </span>
      </div>

      <div class="field">
        <label for="m-file">Manifest PDF</label>
        <input id="m-file" type="file" accept=".pdf,application/pdf" data-testid="manifest-file-input" @change="onFileSelected" />
        <span v-if="fieldErrors.file" class="field-error" data-testid="manifest-error-file">
          {{ fieldErrors.file }}
        </span>
      </div>
    </div>

    <button class="btn" type="button" data-testid="manifest-upload-btn" :disabled="uploading" @click="onUpload">
      Upload Manifest PDF
    </button>

    <h4>Submitted Manifests</h4>
    <table class="data-table">
      <thead>
        <tr>
          <th>Ref</th>
          <th>Vessel</th>
          <th>Filename</th>
          <th>Declarant</th>
          <th>Declared Duty</th>
          <th>SHA-256</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="m in store.manifests"
          :key="m.id"
          :data-testid="`manifest-row-${m.manifestRef}`"
        >
          <td>{{ m.manifestRef }}</td>
          <td>{{ m.vesselCode }}</td>
          <td>{{ m.filename }}</td>
          <td>{{ m.declarantCode }}</td>
          <td>{{ formatDutyCell(m.totalDeclaredDutyUsd) }}</td>
          <td><code>{{ m.sha256Hex.slice(0, 12) }}</code></td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
