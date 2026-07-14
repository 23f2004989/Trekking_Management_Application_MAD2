<template>
  <div class="dashboard-bg">
    
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">Welcome to the Trek</a>
                    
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
            <table class="table table-striped">
                <thead>
                    <tr>
                        <th scope="col">Trek Id</th>
                        <th scope="col">Trek Name</th>  
                        <th scope="col">Location</th>  
                        <th scope="col">Booking Date</th>                                
                        <th scope="col">Start Date</th>
                        <th scope="col">End Date</th>
                        <th scope="col">Status</th>
                    </tr>
                </thead>
                <tbody>
                                
                    <tr v-for="(item, index) in completedbookings" :key="index">
                        <th scope="row">{{ item.trek.trek_id }}</th>
                        <td>{{ item.trek.Trek_name }}</td>
                        <td>{{ item.trek.location }}</td>
                        <td>{{ item.booking.booking_date }}</td>
                        <td>{{ item.slot.start_date }}</td>
                        <td>{{ item.slot.end_date }}</td>
                        <td>{{ item.slot.status }}</td>
                    </tr>
                        
                </tbody>
            </table>
            <div class="container mt-3">
                <DownloadB />
            </div>
        </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios';
import DownloadB from './download_b.vue';

export default {
    name: 'CompletedTreks',
    components: { DownloadB },
    props: ['userId'],
    data() {
        return {
            completedbookings: []
        }
    },
    mounted() {
        axios.get(`/api/user_completed/${this.userId}`)
        .then(response => {
            this.completedbookings = response.data;
        })
        .catch(error => {
            console.log(error);
        })
    }
}
</script>