<template>
  <div id="main">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
      <div class="container-fluid">
        <a class="navbar-brand" href="#">Staff Dashboard</a>
        <a :href="`/update/${userId}`"><button type="button" class="btn btn-outline-secondary">Profile</button></a>
      </div>
    </nav>

    <div class="container mt-4">
      <h5>Availability</h5>
      <div class="mb-3">
        <div v-for="slot in slotNames" :key="slot" class="form-check form-check-inline">
          <input class="form-check-input" type="checkbox"
                 :checked="myAvailability[slot]"
                 @change="toggleAvailability(slot, $event.target.checked)" />
          <label class="form-check-label">{{ slot }}</label>
        </div>
      </div>

      <h5>Ongoing Treks</h5>
      <table class="table table-bordered table-sm mb-4">
        <thead><tr><th>Trek</th><th>Slot</th><th>Dates</th><th>Participants</th><th>Status</th></tr></thead>
        <tbody>
          <tr v-for="e in ongoingTreks" :key="e.slot_id">
            <td><a :href="`/trek_participants/${e.trek_id}?slot=${e.slot_name}`">{{ e.trek_name }}</a></td>            
            <td>{{ e.slot_name }}</td>
            <td>{{ e.start_date }} - {{ e.end_date }}</td>
            <td>{{ e.participant_count }}</td>
            <td>
              <select class="form-select form-select-sm" :value="e.status"
                      @change="updateStatus(e.trek_id, e.slot_id, $event.target.value)">
                <option value="Pending">Pending</option>
                <option value="Approved">Approved</option>
                <option value="Started">Started</option>
                <option value="Open">Open</option>
                <option value="Completed">Completed</option>
                <option value="Closed">Closed</option>
              </select>
            </td>
          </tr>
        </tbody>
      </table>

      <h5>Completed / Closed</h5>
      <table class="table table-bordered table-sm">
        <thead><tr><th>Trek</th><th>Slot</th><th>Dates</th><th>Status</th></tr></thead>
        <tbody>
          <tr v-for="e in completedSlots" :key="e.slot_id">
            <td><a :href="`/trek_participants/${e.trek_id}?slot=${e.slot_name}`">{{ e.trek_name }}</a></td>            
            <td>{{ e.slot_name }}</td>
            <td>{{ e.start_date }} - {{ e.end_date }}</td><td>{{ e.status }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
const props = defineProps(['userId'])
const sid = props.userId

const thisStf = ref(null)
const ongoingTreks = ref([])
const completedSlots = ref([])
const myAvailability = ref({})
const slotNames = ref(['Slot 1', 'Slot 2', 'Slot 3'])

async function loadData() {
  const endpoint = sid ? `/api/staff_dash/${sid}` : '/api/staff_dash'
  const res = await fetch(endpoint)
  const data = await res.json()
  thisStf.value = data.this_stf
  ongoingTreks.value = data.ongoing_treks
  completedSlots.value = data.completed_slots
  myAvailability.value = data.my_availability
  slotNames.value = data.slot_names
}

async function toggleAvailability(slot, checked) {
  await fetch(`/api/staff/availability/${sid}/${encodeURIComponent(slot)}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ is_available: checked })
  })
  await loadData()
}

async function updateStatus(trekId, slotId, status) {
  await fetch(`/api/staff/trek_status/${trekId}/${sid}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status_sc: status, slot_id: slotId })
  })
  await loadData()
}

onMounted(loadData)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>