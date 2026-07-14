<template>
  <ImageComponent v-if="page === 'completed'" :userId="userId" />
  <ApprovedTreks v-else-if="page === 'approved'" :userId="userId" />
  <BookedTreks v-else-if="page === 'booked'" :userId="userId" />
  <AvailableTreks v-else-if="page === 'dash'" :userId="userId" />
  <Home v-else-if="page === 'home'" />
  <DownloadB v-else />
</template>

<script setup>
import ImageComponent from './components/image.vue'
import AvailableTreks from './components/udash.vue'
import ApprovedTreks from './components/uappt.vue'
import BookedTreks from './components/bookedt.vue'
import Home from './components/home.vue'
import DownloadB from './components/download_b.vue'

const props = defineProps(['userId', 'page'])
</script>
