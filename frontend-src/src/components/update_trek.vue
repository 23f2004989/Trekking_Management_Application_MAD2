<template>
  <div id="main">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
      <div class="container-fluid">
        <a class="navbar-brand" href="/admin_dash_tnt">Welcome to the Trek</a>
        <a href="/admin_dash_tnt">
          <button type="button" class="btn btn-outline-secondary">Back to Dashboard</button>
        </a>
      </div>
    </nav>

    <div class="container mt-4" style="max-width: 600px;">
      <h4 class="mb-3">Update Trek — {{ trekId }}</h4>

      <div v-if="errorMsg" class="alert alert-danger">{{ errorMsg }}</div>
      <div v-if="saved" class="alert alert-success">Saved.</div>

      <form v-if="loaded" @submit.prevent="save">
        <div class="mb-3">
          <label class="form-label">Name</label>
          <input class="form-control" v-model="form.name" required />
        </div>
        <div class="mb-3">
          <label class="form-label">Location</label>
          <input class="form-control" v-model="form.loc" required />
        </div>
        <div class="mb-3">
          <label class="form-label">Difficulty</label>
          <input class="form-control" v-model="form.dif" required />
        </div>
        <div class="mb-3">
          <label class="form-label">Duration</label>
          <input class="form-control" v-model="form.dur_trek" required />
        </div>
        <div class="mb-3">
          <label class="form-label">Extra Activities</label>
          <input class="form-control" v-model="form.ea_trek" />
        </div>
        <div class="mb-3">
          <label class="form-label">Details</label>
          <textarea class="form-control" v-model="form.dtrek" rows="4"></textarea>
        </div>

        <button type="submit" class="btn btn-primary" :disabled="submitting">
          {{ submitting ? 'Saving…' : 'Save Changes' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'

defineProps(['userId'])

// t_id comes from the URL path: /update_trek/<t_id>
const trekId = window.location.pathname.split('/').filter(Boolean).pop()

const form = reactive({ name: '', loc: '', dif: '', dur_trek: '', ea_trek: '', dtrek: '' })
const loaded = ref(false)
const saved = ref(false)
const submitting = ref(false)
const errorMsg = ref('')

async function loadTrek() {
  try {
    const res = await fetch(`/api/admin/trek/${trekId}/details`)
    const data = await res.json()
    if (!res.ok) {
      errorMsg.value = data.error || 'Failed to load trek.'
      return
    }
    Object.assign(form, data)
    loaded.value = true
  } catch (err) {
    errorMsg.value = 'Network error — please try again.'
  }
}

async function save() {
  saved.value = false
  errorMsg.value = ''
  submitting.value = true
  try {
    const res = await fetch(`/api/admin/trek/${trekId}/details`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form)
    })
    const data = await res.json()
    if (!res.ok) {
      errorMsg.value = data.error || 'Failed to save.'
      return
    }
    saved.value = true
  } catch (err) {
    errorMsg.value = 'Network error — please try again.'
  } finally {
    submitting.value = false
  }
}

onMounted(loadTrek)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>