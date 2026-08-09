<template>
  <div id="main">
    <div class="container mt-4">
      <h2>{{ data.trek_name }}</h2>
      <div v-if="data.slot_name">
        <strong>{{ data.slot_name }}</strong> | {{ data.start_date }} → {{ data.end_date }}
      </div>

      <h5 class="mt-3">Assigned Staff</h5>
      <table class="table table-bordered">
        <thead><tr><th>Staff Name</th><th>Phone</th><th>Email</th></tr></thead>
        <tbody>
          <tr v-for="(s, i) in data.assigned_staff" :key="i">
            <td>{{ s.username }}</td><td>{{ s.phone }}</td><td>{{ s.email }}</td>
          </tr>
          <tr v-if="!data.assigned_staff || data.assigned_staff.length === 0">
            <td colspan="3" class="text-muted">No staff assigned</td>
          </tr>
        </tbody>
      </table>

      <h5 class="mt-3">Participants</h5>
      <table class="table table-bordered">
        <thead><tr><th>Name</th><th>Phone</th><th>Email</th><th></th></tr></thead>
        <tbody>
          <tr v-for="(b, i) in data.bookings" :key="i">
            <td>{{ b.username }}</td><td>{{ b.phone || '-' }}</td><td>{{ b.email || '-' }}</td>
            <td><button class="btn btn-sm btn-outline-danger" @click="removeParticipant(b.user_id)">Remove</button></td>
          </tr>
          <tr v-if="!data.bookings || data.bookings.length === 0">
            <td colspan="4" class="text-muted">No bookings for this slot</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const trekId = window.location.pathname.split('/').filter(Boolean).pop()
const params = new URLSearchParams(window.location.search)
const slot = params.get('slot') || ''

const data = ref({})

async function loadData() {
  const res = await fetch(`/api/admin/trek_participants/${trekId}?slot=${encodeURIComponent(slot)}`)
  data.value = await res.json()
}

async function removeParticipant(userId) {
  await fetch(`/api/admin/remove_participant/${trekId}/${userId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ slot })
  })
  await loadData()
}

onMounted(loadData)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>