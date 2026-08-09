<template>
  <div id="main">
    <div class="container mt-4">
      <div class="d-flex justify-content-between align-items-center my-3">
        <h3 class="m-0">Trek History</h3>
        <a :href="`/user_dash?id=${userId}`"><button class="btn btn-primary">Go to Dashboard</button></a>
      </div>

      <table class="table table-bordered">
        <thead>
          <tr>
            <th>Trek ID</th><th>Trek Name</th><th>Location</th><th>Duration</th>
            <th>Start Date</th><th>End Date</th><th>Status</th><th>Details</th><th>Casualty/Injury</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(s, i) in slots" :key="i">
            <td>{{ s.trek_id }}</td><td>{{ s.trek_name }}</td><td>{{ s.location }}</td>
            <td>{{ s.duration }}</td><td>{{ s.start_date }}</td><td>{{ s.end_date }}</td>
            <td>{{ s.status }}</td>
            <td><span v-for="(d, j) in s.details" :key="j">{{ d }}</span></td>
            <td>{{ s.comcan_status || '-' }}</td>
          </tr>
          <tr v-if="slots.length === 0">
            <td colspan="9" class="text-center text-muted py-5">No completed trek history found.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
const props = defineProps(['userId'])
const slots = ref([])

const trekId = window.location.pathname.split('/').filter(Boolean).pop()

onMounted(async () => {
  const res = await fetch(`/api/user_view_history/${trekId}`)
  slots.value = await res.json()
})
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>