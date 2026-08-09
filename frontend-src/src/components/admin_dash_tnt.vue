<template>
  <div id="main">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
      <div class="container-fluid">
        <a class="navbar-brand" href="#">Welcome to the Trek</a>

        <form class="d-flex" role="search" @submit.prevent="onSearch">
          <input
            class="form-control me-2"
            type="text"
            name="search"
            v-model="searchQuery"
            placeholder="Search"
            aria-label="Search"
          />
          <button class="btn btn-outline-success" type="submit">Search</button>
        </form>

        <a class="nav-link" href="/admin_start_trek">
          <button type="button" class="btn btn-primary">Start Trek</button>
        </a>
        <a class="nav-link" href="/create_trek">
          <button type="button" class="btn btn-primary">Create Trek</button>
        </a>
        <a href="/">
          <button type="button" class="btn btn-primary" @click="logout">Log out</button>
        </a>
      </div>
    </nav>

    <div id="canvas">
      <!-- Flash messages -->
      <div
        v-for="(msg, idx) in flashMessages"
        :key="idx"
        :class="['alert', `alert-${msg.category}`, 'container', 'mt-2']"
      >
        {{ msg.text }}
      </div>

      <div class="page-container">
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
        <br />

        <!-- STAFF AVAILABILITY TABLE -->
        <div class="container mt-2 mb-4">
          <h5 class="mb-3">Staff Availability</h5>
          <table class="table table-bordered table-sm">
            <thead>
              <tr>
                <th>Slot</th>
                <th>Available Staff</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="slotName in slotNames" :key="slotName">
                <td><strong>{{ slotName }}</strong></td>
                <td>
                  <span v-if="slotAvailability[slotName] && slotAvailability[slotName].length">
                    <span v-for="stf in slotAvailability[slotName]" :key="stf.id">
                      {{ stf.username }},
                    </span>
                  </span>
                  <span v-else class="text-muted small">No staff available yet</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- TREK CARDS -->
        <div class="card mb-4" v-for="trek in visibleTreks" :key="trek.trek_id">
          <div class="card-header d-flex justify-content-between align-items-center">
            <div>
              <strong v-html="highlight(trek.trek_id)"></strong>
              &mdash;
              <span v-html="highlight(trek.Trek_name)"></span>
              (<span v-html="highlight(trek.location)"></span>,
              <span v-html="highlight(trek.difficulty)"></span>,
              <span v-html="highlight(trek.duration)"></span>)
              <template v-if="trek.extra_activities">
                <span v-html="highlight(trek.extra_activities)"></span>,
                <span v-html="highlight(trek.details && trek.details.details)"></span>
              </template>
            </div>

            <a :href="`/update_trek/${trek.trek_id}`">
              <button type="button" class="btn btn-primary">Update</button>
            </a>

            <form @submit.prevent="removeTrek(trek.trek_id)" style="display:inline;">
              <button type="submit" class="btn btn-outline-danger btn-sm">Remove Trek</button>
            </form>
          </div>

          <div class="card-body">
            <!-- Existing slots table -->
            <table class="table table-sm align-middle">
              <thead>
                <tr>
                  <th>Slot</th>
                  <th>Start Date</th>
                  <th>End Date</th>
                  <th>Assigned Staff</th>
                  <th>Status</th>
                  <th>Max Participants Allowed</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="slot in visibleSlots(trek)" :key="slot.slot_id">
                  <td v-html="highlight(slot.slot_name)"></td>
                  <td>{{ formatDate(slot.start_date) }}</td>
                  <td>{{ formatDate(slot.end_date) }}</td>
                  <td>{{ assignedStaffNames(slot.assigned_staff) }}</td>
                  <td>{{ slot.status || '-' }}</td>
                  <td>{{ slot.max_participants || 30 }}</td>
                  <td>
                    <form @submit.prevent="removeSlot(slot.slot_id)" style="display:inline;">
                      <button type="submit" class="btn btn-outline-danger btn-sm">Remove</button>
                    </form>
                  </td>
                </tr>
                <tr v-if="visibleSlots(trek).length === 0">
                  <td colspan="7" class="text-muted">No slots scheduled yet.</td>
                </tr>
              </tbody>
            </table>

            <!-- ADD NEW SLOT FORM -->
            <form
              :id="`form-update-${trek.trek_id}`"
              class="row gy-2 gx-3 align-items-end"
              @submit.prevent="addSlot(trek.trek_id)"
            >
              <div class="col-auto">
                <label class="form-label small mb-0">Slot</label>
                <select
                  class="form-select form-select-sm"
                  v-model="newSlotForms[trek.trek_id].availability"
                >
                  <option value="Slot 1">Slot 1: March - Mid April</option>
                  <option value="Slot 2">Slot 2: Mid April - May End</option>
                  <option value="Slot 3">Slot 3: Mid September - October End</option>
                </select>
              </div>

              <div class="col-auto">
                <label class="form-label small mb-0">Start Date</label>
                <input
                  type="date"
                  class="form-control form-control-sm slot-start-date"
                  v-model="newSlotForms[trek.trek_id].start_date"
                />
              </div>

              <div class="col-auto">
                <label class="form-label small mb-0">End Date</label>
                <input
                  type="date"
                  class="form-control form-control-sm slot-end-date"
                  v-model="newSlotForms[trek.trek_id].end_date"
                />
              </div>

              <!-- STAFF DROPDOWN — filtered to the chosen slot -->
              <div class="col-auto">
                <label class="form-label small mb-0">Assign Staff</label>
                <select
                  class="form-select form-select-sm"
                  style="min-width:160px;"
                  multiple
                  v-model="newSlotForms[trek.trek_id].assigned_staff"
                >
                  <option
                    v-for="stf in staffForSlot(newSlotForms[trek.trek_id].availability)"
                    :key="stf.id"
                    :value="stf.id"
                  >
                    {{ stf.username }} &mdash; {{ newSlotForms[trek.trek_id].availability }}
                  </option>
                </select>
              </div>

              <div class="col-auto">
                <label class="form-label small mb-0">Max Participants</label>
                <input
                  type="number"
                  class="form-control form-control-sm"
                  min="1"
                  max="100"
                  v-model.number="newSlotForms[trek.trek_id].max_participants"
                  required
                />
              </div>

              <div class="col-auto">
                <button type="submit" class="btn btn-outline-success btn-sm">Add Slot</button>
              </div>
            </form>
          </div>
        </div>
          <a href="/view_completed_treks">
            <button class="btn btn-sm btn-success" id="buttona">View Completed Treks</button>
          </a>
      </div>
    </div>
  </div>
</template>

<script setup>

import { reactive, ref, computed, onMounted, watch } from 'vue'

const API_BASE = '/api/admin' // adjust to match your Flask API prefix

const searchQuery = ref('')
const flashMessages = ref([]) // [{ category, text }]

const totalTreks = ref(0)
const totalUsers = ref(0)
const totalStaff = ref(0)
const totalBookings = ref(0)

const slotNames = ['Slot 1', 'Slot 2', 'Slot 3']
const slotAvailability = reactive({ 'Slot 1': [], 'Slot 2': [], 'Slot 3': [] })
const staffLookup = reactive({}) // { staffId: username }

const allTreks = ref([])
const newSlotForms = reactive({}) // per-trek add-slot form state

const visibleTreks = computed(() =>
  allTreks.value.filter((t) => t.is_visible !== false)
)

function visibleSlots(trek) {
  return (trek.slots || []).filter((s) => s.is_visible)
}

function ensureFormState(trekId) {
  if (!newSlotForms[trekId]) {
    newSlotForms[trekId] = {
      availability: 'Slot 1',
      start_date: '',
      end_date: '',
      assigned_staff: [],
      max_participants: 20,
    }
  }
}

function staffForSlot(slotName) {
  return slotAvailability[slotName] || []
}

function assignedStaffNames(assignedStaff) {
  if (!assignedStaff) return 'Unassigned'
  return assignedStaff
    .split(',')
    .map((id) => staffLookup[id.trim()] || 'Unknown')
    .join(', ')
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  if (isNaN(d)) return dateStr
  return d.toISOString().slice(0, 10)
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

// Reproduces the Jinja `highlight` filter: wraps the matched search
// term (case-insensitive) in <mark></mark>.
function highlight(value) {
  const text = value == null ? '' : String(value)
  const safe = escapeHtml(text)
  const q = searchQuery.value.trim()
  if (!q) return safe
  const escapedQ = q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const re = new RegExp(`(${escapedQ})`, 'ig')
  return safe.replace(re, '<mark>$1</mark>')
}

async function loadDashboard() {
  try {
    const res = await fetch(
      `${API_BASE}/dashboard?search=${encodeURIComponent(searchQuery.value)}`
    )
    if (!res.ok) throw new Error(`Failed to load dashboard (${res.status})`)
    const data = await res.json()

    totalTreks.value = data.total_treks ?? 0
    totalUsers.value = data.total_u ?? 0
    totalStaff.value = data.total_s ?? 0
    totalBookings.value = data.total_bookings ?? 0

    slotNames.forEach((name) => {
      slotAvailability[name] = data.slot_availability?.[name] ?? []
    })

    Object.keys(staffLookup).forEach((k) => delete staffLookup[k])
    Object.assign(staffLookup, data.staff_lookup ?? {})

    allTreks.value = data.treks ?? []
    allTreks.value.forEach((t) => ensureFormState(t.trek_id))

    flashMessages.value = data.flash_messages ?? []
  } catch (err) {
    flashMessages.value = [{ category: 'danger', text: err.message }]
  }
}

function onSearch() {
  loadDashboard()
}

async function removeTrek(trekId) {
  if (!confirm('Remove this trek?')) return
  try {
    const res = await fetch(`${API_BASE}/trek/${trekId}/remove`, { method: 'POST' })
    if (!res.ok) throw new Error('Failed to remove trek')
    await loadDashboard()
  } catch (err) {
    flashMessages.value = [{ category: 'danger', text: err.message }]
  }
}

async function removeSlot(slotId) {
  if (!confirm('Remove this slot?')) return
  try {
    const res = await fetch(`${API_BASE}/slot/${slotId}/remove`, { method: 'POST' })
    if (!res.ok) throw new Error('Failed to remove slot')
    await loadDashboard()
  } catch (err) {
    flashMessages.value = [{ category: 'danger', text: err.message }]
  }
}

async function addSlot(trekId) {
  const form = newSlotForms[trekId]
  try {
    const res = await fetch(`${API_BASE}/trek/${trekId}/update_info`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        availability: form.availability,
        start_date: form.start_date,
        end_date: form.end_date,
        assigned_staff: form.assigned_staff.join(','),
        max_participants: form.max_participants,
      }),
    })
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}))
      throw new Error(errData.error || 'Failed to add slot')
    }
    await loadDashboard()
    ensureFormState(trekId)
    Object.assign(newSlotForms[trekId], {
      availability: 'Slot 1',
      start_date: '',
      end_date: '',
      assigned_staff: [],
      max_participants: 20,
    })
  } catch (err) {
    flashMessages.value = [{ category: 'danger', text: err.message }]
  }
}

function logout() {
  fetch('/logout', { method: 'POST' }).catch(() => {})
}

onMounted(loadDashboard)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>