<template>
  <div>
    <button
      id="export-btn"
      class="btn btn-primary"
      @click="startExport"
      :disabled="isProcessing"
      >
        Download Trek History
    </button>
    <p v-if="statusMessage" class="alert" :class="alertClass">{{ statusMessage }}</p>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue';

const isProcessing = ref(false);
const statusMessage = ref('');
const state = ref('');

const alertClass = computed(() => {
  if (state.value === 'SUCCESS') return 'alert-success';
  if (state.value === 'FAILURE') return 'alert-danger';
  return 'alert-info';
});

function startExport() {
  isProcessing.value = true;
  state.value = 'PENDING';
  statusMessage.value = 'Starting export..';

  fetch('/export_bookings', { method: 'POST'})
    .then(res => res.json())
    .then(data => pollExportStatus(data.task_id));
}

function pollExportStatus(taskId) {
  const interval = setInterval(() => {
    fetch(`/export_status/${taskId}`)
      .then(res => res.json())
      .then(data => {
        state.value = data.state;

        if (data.state === 'SUCCESS') {
          clearInterval(interval);
          isProcessing.value = false;
          statusMessage.value = 'Export ready! Downloading..';
          window.location.href = `/download_export/${data.filename}`;

          setTimeout(() => {
            statusMessage.value = '';
            state.value = '';
          }, 4000);
        } else if (data.state === 'FAILURE') {
          clearInterval(interval);
          isProcessing.value = false;
          statusMessage.value = 'Export failed: ' + data.error;
        } else {
          statusMessage.value = `Processing... (${data.state})`;
        }
      });
  }, 2000);
}
</script>


        
        

