<template>
    <div id="main">
        <div id="canvas">
            <div id="formbody_staff">
                <form @submit.prevent="doRegister">
                    <h2>Registration</h2>
                    <div class="mb-3">
                        <label for="name" class="form-label">Name</label>
                        <input type="text" class="form-control" id="name" v-model="username">
                    </div>
                    <div class="mb-3">
                        <label for="email" class="form-label">Email</label>
                        <input type="email" class="form-control" id="email" v-model="email">
                    </div>
                    <div class="mb-3">
                        <label for="phone" class="form-label">Phone Number</label>
                        <input type="text" class="form-control" id="phone" v-model="pno">
                    </div>
                    
                    <div class="mb-3">
                        <label for="assigned_trek" class="form-label">Password</label>
                        <input type="password" class="form-control" id="assigned_trek" v-model="pwd">
                    </div>
                    <p v-if="errorMsg" class="text-danger">{{ errorMsg }}</p>
                    <div class="mb-3">
                    
                        <button type="submit" class="btn btn-primary">Register</button><br>
                        Are you already registered?<a href="/login"> Login here.</a>
                    </div>
                </form>
                
    
                
            </div>            
        </div>
    </div>
</template>
<script>
import axios from 'axios'
export default {
    name: 'Register',
    data() {
        return {username: '', email: '', phone: '', password: '', errorMsg: '' }
    },
    methods: {
        doRegister() {
            axios.post('/api/register', {
                username: this.username,
                email: this.email,
                pno: this.pno,
                pwd: this.password
            })
            .then(response => {
                window.location.href = response.data.redirect
            })
            .catch(error => {
                if (error.response?.data?.error === 'already_exist') {
                    this.errorMsg = 'This name or email already exists.'
                } else {
                    this.errorMsg = 'Registration failed. Please try again.'
                }
            })            
        }
    }
}
</script>
