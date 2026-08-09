<template>
    <div id="canvas">
        <div id="formbody_login">
            <h2 class="text-center">Login Form</h2>
            <form @submit.prevent="doLogin">
                <div class="mb-3">
                    <label class="form-label">Usermail</label>
                    <input type="text" class="form-control" v-model="email">
                </div>
                <div class="mb-3">
                    <label class="form-label">Password</label>
                    <input type="password" class="form-control" v-model="password">
                </div>
                <p v-if="errorMsg" class="text-danger">{{ errorMsg }}</p>
                <div class="text-center">
                    <button type="submit" class="btn btn-primary">Login</button><br>
                    Are you already registered?
                    <a class="btn btn-link" href="/register">Register here.</a>
                </div>
            </form>
        </div>
    </div>
</template>

<script>
import axios from 'axios'

export default {
    name: 'Login',
    data() {
        return { email: '', password: '', errorMsg: '' }
    },
    methods: {
        doLogin() {
            axios.post('/api/login', { email: this.email, pwd: this.password })
                .then(response => {
                    window.location.href = response.data.redirect
                })
                .catch(error => {
                    this.errorMsg = error.response?.data?.error || 'Login failed'
                })
        }
    }
}
</script>