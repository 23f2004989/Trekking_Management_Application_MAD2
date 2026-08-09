<template>
  <div class="dashboard-bg">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">Welcome to the Trek</a>
        
        
        </div>
    
    
    
    </nav>
    <div class="page-container">
        <div class="container mt-4" id="user_at">
            <a :href="`/user_dash?id=${userId}`"><button type="button" class="btn btn-outline-secondary">Available Treks</button></a>
            <a :href="`/user_book?id=${userId}`"><button type="button" class="btn btn-outline-secondary">Booked Treks</button></a>
            <a :href="`/user_approved_treks/${userId}`"><button type="button" class="btn btn-outline-secondary">Approved Treks</button></a>
            <a :href="`/user_completed?id=${userId}`"><button type="button" class="btn btn-outline-secondary">Completed Treks</button></a>
        </div>
        &nbsp;
        <div class="table_of_treks">
            <table class="table table-bordered">
                <thead>
                    <tr>
                        <th scope="col">Trek Id</th>
                        <th scope="col">Trek Name</th>
                        <th scope="col">Slot</th>
                        <th scope="col">Start Date</th>
                        <th scope="col">End Date</th>
                        <th scope="col">Trekker Staff Name</th>
                        <th scope="col">Trekker Staff Details</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(ts, index) in trekData" :key="index">
                        <th scope="row">{{ ts.trek.trek_id }}</th>
                        <td>{{ ts.trek.Trek_name }}</td>
                        <td>{{ ts.bookings.slot }}</td>
                        <td>{{ ts.trek.start_date }}</td>
                        <td>{{ ts.trek.end_date }}</td>
                        <td>{{ ts.staff ? ts.staff.username : '-' }}</td>
                        <td>{{ ts.staff ? ts.staff.phone : '-' }}</td>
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
    name: 'ApprovedTreks',
    props: ['userId'],
    data() {
        return {
            trekData: []
        }
    },
    mounted() {
        axios.get(`/api/user_approved_treks/${this.userId}`)
        .then(response => {
            this.trekData = response.data;
        })
        .catch(error => {
            console.log(error);
        })
    }
}
</script>