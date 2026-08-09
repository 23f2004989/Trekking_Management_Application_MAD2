<template>
  <div id="main">
    <div class="container mt-4">
      <div class="d-flex justify-content-between align-items-center my-3">
        <h3 class="m-0">Trek History</h3>
        <a href="/admin_dash_tnt"><button class="btn btn-primary">Go to Dashboard</button></a>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr>
            <th>Trek ID</th><th>Trek Name</th><th>Location</th><th>Duration</th>
            <th>Start Date</th><th>End Date</th><th>Casualty/Injury</th><th>Add</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(s, i) in slots" :key="i">
            <td>{{ s.trek_id }}</td>
            <td><a :href="`/trek_participants/${s.trek_id}?slot=${s.slot_name}`">{{ s.trek_name }}</a></td>
            <td>{{ s.location }}</td>
            <td>{{ s.duration }}</td>
            <td>{{ s.start_date }}</td>
            <td>{{ s.end_date }}</td>
            <td>
              <div v-if="s.comcan_status.length" v-for="(c, j) in s.comcan_status" :key="j">{{ c }}</div>
              <span v-else class="text-muted">No record</span>
            </td>
            <td>
              <form class="d-flex gap-1" @submit.prevent="addNote(s)">
                <input class="form-control form-control-sm" v-model="notes[i]" placeholder="Add note..." required />
                <button type="submit" class="btn btn-sm btn-outline-primary">Add</button>
              </form>
            </td>
          </tr>
          <tr v-if="slots.length === 0">
            <td colspan="8" class="text-center text-muted py-5">No completed treks yet.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
const slots = ref([])
const notes = reactive({})

async function loadData() {
  const res = await fetch('/api/admin/completed_treks')
  slots.value = await res.json()
}

async function addNote(s) {
  const idx = slots.value.indexOf(s)
  await fetch('/api/admin/add_comcan_details', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ trek_id: s.trek_id, ref_start_date: s.start_date, details: notes[idx] })
  })
  notes[idx] = ''
  await loadData()
}

onMounted(loadData)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>