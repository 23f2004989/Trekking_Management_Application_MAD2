<template>
  <div id="main">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
      <div class="container-fluid">
        <a class="navbar-brand" href="#">Welcome to the Trek</a>
        <div class="d-flex align-items-center gap-3">
          <a :href="`/user_dash?id=${userId}`" class="nav-link p-0">
            <button type="button" class="btn btn-primary">Go to Dashboard</button>
          </a>
        </div>
      </div>
    </nav>

    <div id="canvas">
      <div class="page-container">
        <div v-if="errorMsg" class="alert alert-danger">{{ errorMsg }}</div>

        <h1>Once payment is done on the given phone number, you'll receive your bill on the beginning of the Trek Day</h1>
        <h1>Rs 10,000 for the Trek</h1>
        <h2>+91 9826827ABC</h2>
        <h1>If by any chance the Trek is cancelled, it will be shown in your Booked Treks that the Trek is Cancelled and your payment will be refunded back to you within a week</h1>
        <p>Once the payment is received your treks will be shown Approved Treks if not shown in 48 hrs please contact the team through mail helpdesk@trekkers.com</p>

        <br />
        <button
          type="button"
          class="btn btn-primary"
          style="margin-left: 20px;"
          :disabled="submitting"
          @click="markPaid"
        >
          {{ submitting ? 'Processing…' : 'Paid' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps(['userId'])

// trek_id, slot, booking_date come from the URL query string
// (the "Book Now" button in AvailableTreks.vue navigates here with these params)
const params = new URLSearchParams(window.location.search)
const trekId = params.get('trek_id')
const slot = params.get('slot')
const bookingDate = params.get('booking_date')
const userId = params.get('user_id') || props.userId

const submitting = ref(false)
const errorMsg = ref('')

async function markPaid() {
  submitting.value = true
  errorMsg.value = ''
  try {
    const res = await fetch('/book_trek_action', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        trek_id: trekId,
        user_id: userId,
        slot: slot,
        booking_date: bookingDate
      })
    })
    const data = await res.json()

    if (data.error) {
      errorMsg.value =
        data.error === 'already_booked' ? "You've already booked this slot." :
        data.error === 'booking_full' ? 'This slot is now full.' :
        'Something went wrong.'
      return
    }

    window.location.href = `/user_dash?id=${userId}`
  } catch (err) {
    errorMsg.value = 'Booking failed, please try again.'
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>