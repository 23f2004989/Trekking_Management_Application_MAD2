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
      <h4 class="mb-3">Create Trek</h4>

      <div v-if="errorMsg" class="alert alert-danger">{{ errorMsg }}</div>

      <form @submit.prevent="submitTrek">
        <div class="mb-3">
          <label class="form-label">Trek ID</label>
          <input class="form-control" v-model="form.trek_id" required />
        </div>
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
          <label class="form-label">Status</label>
          <input class="form-control" v-model="form.sdate" />
        </div>
        <div class="mb-3">
          <label class="form-label">Details</label>
          <textarea class="form-control" v-model="form.dtrek" rows="4"></textarea>
        </div>

        <button type="submit" class="btn btn-primary" :disabled="submitting">
          {{ submitting ? 'Creating…' : 'Create Trek' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'

const props = defineProps(['userId'])

const form = reactive({
  trek_id: '', name: '', loc: '', dif: '',
  dur_trek: '', ea_trek: '', sdate: '', dtrek: ''
})
const errorMsg = ref('')
const submitting = ref(false)

async function submitTrek() {
  errorMsg.value = ''
  submitting.value = true
  try {
    const res = await fetch('/api/admin/trek/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form)
    })
    const data = await res.json()
    if (!res.ok) {
      errorMsg.value = data.error === 'already_exist'
        ? 'A trek with this ID or name already exists.'
        : (data.error || 'Failed to create trek.')
      return
    }
    window.location.href = data.redirect
  } catch (err) {
    errorMsg.value = 'Network error — please try again.'
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>