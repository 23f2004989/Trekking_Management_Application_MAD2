import { createApp } from 'vue'
import App from './App.vue'
import './image_fol/user.css'

const appElement = document.getElementById('app')
const userId = appElement.dataset.userId
const page = appElement.dataset.page

createApp(App, {userId, page}).mount('#app')