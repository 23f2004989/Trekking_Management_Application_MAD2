<template>
  <ImageComponent v-if="page === 'completed'" :userId="userId" />
  <ApprovedTreks v-else-if="page === 'approved'" :userId="userId" />
  <BookedTreks v-else-if="page === 'booked'" :userId="userId" />
  <AvailableTreks v-else-if="page === 'dash'" :userId="userId" />
  <Home v-else-if="page === 'home'" />
  <Login v-else-if="page === 'login'" />
  <Register v-else-if="page === 'register'" />
  <Payment v-else-if="page === 'payment'" :userId="userId" />
  <admin_dash_tnt v-else-if="page === 'admin_dash_tnt'" :userId="userId" />
  <CreateTrek v-else-if="page === 'create_trek'" :userId="userId" />
  <AdminDashUas v-else-if="page === 'admin_dash_uas'" :userId="userId" />
  <AdminDashBooked v-else-if="page === 'admin_dash_bookedt'" :userId="userId" />
  <AdminRegister v-else-if="page === 'register_admin'" :userId="userId" />
  <AdminDetails v-else-if="page === 'admin_trek_details'" :userId="userId" />
  <StaffDash v-else-if="page === 'staff_dash'" :userId="userId" />
  <StaffProfileUpdate v-else-if="page === 'staff_update'" :userId="userId" />
  <UserProfileUpdate v-else-if="page === 'user_profile'" :userId="userId" />
  <UpdateTrek v-else-if="page === 'update_trek'" :userId="userId" />
  <ViewCompletedTreks v-else-if="page === 'view_completed'" :userId="userId" />
  <TrekParticipants v-else-if="page === 'trek_participants'" :userId="userId" />
  <UserViewHistory v-else-if="page === 'user_view_history'" :userId="userId" />
  <DownloadB v-else /> 
</template>

<script setup>
import ImageComponent from './components/image.vue'
import AvailableTreks from './components/udash.vue'
import ApprovedTreks from './components/uappt.vue'
import BookedTreks from './components/bookedt.vue'
import Home from './components/home.vue'
import DownloadB from './components/download_b.vue'
import Login from './components/login.vue'
import Register from './components/register.vue'
import Payment from './components/user_payment.vue'
import admin_dash_tnt from './components/admin_dash_tnt.vue'
import CreateTrek from './components/CreateTrek.vue'
import AdminDashUas from './components/admin_dash_uas.vue'
import AdminDashBooked from './components/admin_dash_bookedt.vue'
import AdminRegister from './components/admin_register_staff.vue'
import AdminDetails from './components/admin_trek_details.vue'
import StaffDash from './components/staff_dash.vue'
import StaffProfileUpdate from './components/update_staff_profile.vue'
import UserProfileUpdate from './components/user_update_profile.vue'
import UpdateTrek from './components/update_trek.vue'
import ViewCompletedTreks from './components/view_completed_treks.vue'
import TrekParticipants from './components/admin_staff_user_list.vue'
import UserViewHistory from './components/user_view_history.vue'

const props = defineProps(['userId', 'page'])
</script>