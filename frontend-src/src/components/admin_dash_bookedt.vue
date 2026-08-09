<template>
  <div id="main">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
      <div class="container-fluid">
        <a class="navbar-brand" href="/admin_dash_tnt">Welcome to the Trek</a>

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

      <table class="table table-bordered table-sm">
        <thead>
          <tr>
            <th>Booking ID</th><th>User</th><th>Trek</th><th>Slot</th>
            <th>Date</th><th>Status</th><th>Payment</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="b in allBookings" :key="b.bid">
            <td>{{ b.bid }}</td>
            <td>{{ b.username || b.user_id }}</td>
            <td>{{ b.trek_name || b.trek_id }}</td>
            <td>{{ b.slot }}</td>
            <td>{{ b.booking_date || '-' }}</td>
            <td>
              <select class="form-select form-select-sm" :value="b.booking_status"
                      @change="updateBooking(b.bid, 'actions', $event.target.value)">
                <option value="Booked">Booked</option>
                <option value="Approved">Approved</option>
                <option value="Cancelled">Cancelled</option>
                <option value="Completed">Completed</option>
              </select>
            </td>
            <td>
              <select class="form-select form-select-sm" :value="b.payment_status"
                      @change="updateBooking(b.bid, 'actionp', $event.target.value)">
                <option value="unpaid">Unpaid</option>
                <option value="paid">Paid</option>
              </select>
            </td>
          </tr>
          <tr v-if="allBookings.length === 0">
            <td colspan="7" class="text-muted">No bookings found.</td>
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
const allBookings = ref([])
const totalTreks = ref(0)
const totalUsers = ref(0)
const totalStaff = ref(0)
const totalBookings = ref(0)

async function loadData() {
  const res = await fetch(`/api/admin/bookings?search=${encodeURIComponent(searchQuery.value)}`)
  const data = await res.json()
  allBookings.value = data.all_bookings
  totalTreks.value = data.total_treks
  totalUsers.value = data.total_u
  totalStaff.value = data.total_s
  totalBookings.value = data.total_bookings
}

async function updateBooking(bid, field, value) {
  await fetch(`/api/admin/booking/${bid}/status`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ [field]: value })
  })
  await loadData()
}

onMounted(loadData)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>