<template>
  <div id="formbody_staff_update">
    <div class="container mt-4" style="max-width:500px;">
      <h5>Update Profile</h5>
      <div v-if="saved" class="alert alert-success">Saved.</div>
      <form @submit.prevent="save">
        <div class="mb-3"><label class="form-label">Username</label>
          <input class="form-control" v-model="username" disabled /></div>
        <div class="mb-3"><label class="form-label">Email</label>
          <input class="form-control" v-model="email" required /></div>
        <div class="mb-3"><label class="form-label">Phone</label>
          <input class="form-control" v-model="phone" required /></div>
        <button class="btn btn-primary">Save</button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
const props = defineProps(['userId'])
const username = ref(''); const email = ref(''); const phone = ref(''); const saved = ref(false)

async function load() {
  const res = await fetch(`/api/staff/${props.userId}/profile`)
  const data = await res.json()
  username.value = data.username; email.value = data.email; phone.value = data.phone
}
async function save() {
  saved.value = false
  await fetch(`/api/staff/${props.userId}/profile`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: email.value, phone: phone.value })
  })
  saved.value = true
}
onMounted(load)
</script>

<style scoped>
@import 'bootstrap/dist/css/bootstrap.min.css';
</style>