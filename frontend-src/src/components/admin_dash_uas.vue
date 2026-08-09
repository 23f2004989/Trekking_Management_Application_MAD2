<template>
  <div id="main">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
      <div class="container-fluid">
        <a class="navbar-brand" href="/admin_dash_tnt">Welcome to the Trek</a>
        <form class="d-flex" @submit.prevent="loadData">
          <input class="form-control me-2" v-model="searchQuery" placeholder="Search" />
          <button class="btn btn-outline-success" type="submit">Search</button>
        </form>
        <a href="/admin_dash_tnt">
          <button type="button" class="btn btn-primary">Back to Dashboard</button>
        </a>
      </div>
    </nav>

    <div class="container mt-4">
      <a href="/admin_dash_tnt">
        <button type="button" class="btn btn-outline-secondary">
            Total number of Treks &mdash; <strong>{{ totalTreks }}</strong>
        </button>
      </a>
      <a href="/admin_dash_uas">
        <button type="button" class="btn btn-outline-secondary">
            Total number of Users &mdash; <strong>{{ totalUsers }}</strong>
            &amp; Staff &mdash; <strong>{{ totalStaff }}</strong>
        </button>
      </a>
      <a href="/admin_dash_bookedt">
        <button type="button" class="btn btn-outline-secondary">
            Total number of Booked Treks &mdash; <strong>{{ totalBookings }}</strong>
        </button>
      </a>
    <br>

      <h5>Staff</h5>&nbsp;
        <a href="/register_admin">
          <button type="button" class="btn btn-outline-secondary">
            <strong>Register Staff</strong>
          </button>
        </a><br>     
      <table class="table table-bordered table-sm mb-4">
        <thead>
          <tr><th>ID</th><th>Username</th><th>Email</th><th>Phone</th><th>Status</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="stf in allStaff" :key="stf.id">
            <td>{{ stf.id }}</td>
            <td>{{ stf.username }}</td>
            <td>{{ stf.email }}</td>
            <td>{{ stf.phone }}</td>
            <td>{{ stf.status || '-' }}</td>
            <td>
              <select class="form-select form-select-sm" style="width:auto; display:inline-block;"
                      :value="stf.status" @change="updateStaffStatus(stf.id, $event.target.value)">
                <option value="Active">Active</option>
                <option value="Deactivated">Blacklisted</option>
              </select>
            </td>
          </tr>
        </tbody>
      </table>

      <h5>Users</h5>
      <table class="table table-bordered table-sm">
        <thead>
          <tr><th>ID</th><th>Username</th><th>Email</th><th>Phone</th><th>Status</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="u in allUsers" :key="u.id">
            <td>{{ u.id }}</td>
            <td>{{ u.username }}</td>
            <td>{{ u.email }}</td>
            <td>{{ u.phone }}</td>
            <td>{{ u.status || '-' }}</td>
            <td>
              <select class="form-select form-select-sm" style="width:auto; display:inline-block;"
                      :value="u.status" @change="updateUserStatus(u.id, $event.target.value)">
                <option value="Active">Active</option>
                <option value="Deactivated">Deactivated</option>
              </select>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const props = defineProps(['userId'])

const searchQuery = ref('')
const allStaff = ref([])
const allUsers = ref([])
const totalTreks = ref(0)
const totalUsers = ref(0)
const totalStaff = ref(0)
const totalBookings = ref(0)

async function loadData() {
  const res = await fetch(`/api/admin/uas?search=${encodeURIComponent(searchQuery.value)}`)
  const data = await res.json()
  allStaff.value = data.all_staff
  allUsers.value = data.all_users
  totalTreks.value = data.total_treks
  totalUsers.value = data.total_u
  totalStaff.value = data.total_s
  totalBookings.value = data.total_bookings
}

async function updateUserStatus(id, status) {
  await fetch(`/api/admin/user/${id}/status`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status })
  })
  await loadData()
}

async function updateStaffStatus(id, bstatus) {
  await fetch(`/api/admin/staff/${id}/status`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ bstatus })
  })
  await loadData()
}

onMounted(loadData)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>