<template>
  <div id="main">
    <div class="container mt-4">
      <a href="/admin_dash_tnt" class="btn btn-outline-secondary mb-3">Back to Dashboard</a>
      <h1>Trek Details</h1>
      <p v-if="errorMsg" class="text-danger">{{ errorMsg }}</p>
      <p v-else>{{ detailText }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
const detailText = ref('')
const errorMsg = ref('')

const tid = window.location.pathname.split('/').filter(Boolean).pop()

onMounted(async () => {
  try {
    const res = await fetch(`/api/trek/${tid}/detail`)
    const data = await res.json()
    if (!res.ok) { errorMsg.value = data.error || 'Not found.'; return }
    detailText.value = data.details
  } catch (e) {
    errorMsg.value = 'Network error.'
  }
})
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>