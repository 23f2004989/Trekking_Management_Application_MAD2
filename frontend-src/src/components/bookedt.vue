<template>
  <div class="dashboard-bg">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">Welcome to the Trek</a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarSupportedContent" aria-controls="navbarSupportedContent" aria-expanded="false" aria-label="Toggle navigation">
                <span class="navbar-toggler-icon"></span>
            </button>
        
        
        
        </div>
    
    
    
    
    
    
    </nav>
    <div class="page-container">
        <div class="container mt-4" id="user_book">
            <a :href="`/user_dash?id=${userId}`"><button type="button" class="btn btn-outline-secondary">Available Treks</button></a>
            <a :href="`/user_book?id=${userId}`"><button type="button" class="btn btn-outline-secondary">Booked Treks</button></a>
            <a :href="`/user_approved_treks/${userId}`"><button type="button" class="btn btn-outline-secondary">Approved Treks</button></a>
            <a :href="`/user_completed?id=${userId}`"><button type="button" class="btn btn-outline-secondary">Completed Treks</button></a>
        </div>
        <div class="table_of_treks">
            <table class="table">
                <thead>
                    <tr>
                        <th scope="col">Trek Id</th>
                        <th scope="col">Trek Name</th>
                        <th scope="col">Booking Date</th>
                        <th scope="col">Status</th>
                        <th scope="col">Current Payment Status</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(ab, index) in thisBooking" :key="index">
                        <th scope="row">{{ ab.trek_id }}</th>
                        <td>{{ ab.trek_name }}</td>
                        <td>{{ ab.booking_date }}</td>
                        <td>{{ ab.booking_status }}</td>
                        <td>{{ ab.payment_status }}</td>
                    </tr>
                </tbody>
            </table>
        
        
        </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios';

export default {
    name: 'BookedTreks',
    props: ['userId'],
    data() {
        return {
            thisBooking: []
        }
    },
    mounted() {
        axios.get(`/api/user_book?id=${this.userId}`)
        .then(response => {
            this.thisBooking = response.data;
        })
        .catch(error => {
            console.log(error);
        })
    }
}
</script>