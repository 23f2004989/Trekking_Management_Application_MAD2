<template>
  <div class="dashboard-bg">
    <nav class="navbar navbar-expand-lg bg-body-tertiary">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">Welcome to the Trek</a>
            <form class="d-flex" role="search" @submit.prevent="doSearch">
                <input class="form-control me-2" type="text" v-model="searchQuery" placeholder="Search"/>
                <button class="btn btn-outline-success" type="submit">Search</button>
            </form>
            <a href="/"><button type="button" class="btn btn-primary">Log out</button></a>
            <a :href="`/update_user?id=${userId}`">
                <button type="button" class="btn btn-primary">Profile</button>
            </a>
        </div>
    </nav>

    <div class="page-container">
        <div class="container mt-4" id="user_at">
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
                        <th scope="col">Trekking History</th>
                        <th scope="col">Difficulty</th>
                        <th scope="col">Booking Date</th>
                        <th scope="col">Location</th>
                        <th scope="col">Duration</th>
                        <th scope="col">Start Date</th>
                        <th scope="col">End Date</th>
                        <th scope="col">Status</th>
                        <th scope="col">Book</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(ts, index) in allSlots" :key="index">
                        <th scope="row">{{ ts.trek_id }}</th>
                        <td><a :href="`/detail_trek/${ts.trek_id}`">{{ ts.trek_name }}</a></td>
                        <td>
                            <a :href="`/view_user_his/${ts.trek_id}?uid=${userId}`"
                               class="btn btn-sm btn-success">View History</a>
                        </td>
                        <td>{{ ts.difficulty }}</td>
                        <td>
                            <input type="date" class="form-control form-control-sm"
                                   v-model="ts.bookingDate" required/>
                        </td>
                        <td>{{ ts.location }}</td>
                        <td>{{ ts.duration }}</td>
                        <td>{{ ts.start_date }}</td>
                        <td>{{ ts.end_date }}</td>
                        <td>{{ ts.status }}</td>
                        <td>
                            <button type="button" class="btn btn-success btn-sm w-100 fw-bold"
                                    @click="bookTrek(ts)">Book Now</button>
                        </td>
                    </tr>
                    <tr v-if="allSlots.length === 0">
                        <td colspan="10" class="text-center text-muted py-4">No treks available for booking.</td>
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
    name: 'AvailableTreks',
    props: ['userId'],
    data() {
        return {
            allSlots: [],
            searchQuery: ''
        }
    },
    mounted() {
        this.fetchSlots()
    },
    methods: {
        fetchSlots() {
            axios.get(`/api/user_dash`, {
                params: { id: this.userId, search: this.searchQuery }
            })
            .then(response => {
                this.allSlots = response.data.map(slot => ({ ...slot, bookingDate: '' }))
            })
            .catch(error => {
                console.log(error);
            })
        },
        doSearch() {
            this.fetchSlots()
        },
        bookTrek(ts) {
            if (!ts.bookingDate) {
                alert("Please select a booking date.")
                return
            }
            const params = new URLSearchParams({
                trek_id: ts.trek_id,
                user_id: this.userId,
                slot: ts.slot_name,
                booking_date: ts.bookingDate
            })
            window.location.href = `/payment_page?${params.toString()}`
        }
    }
}
</script>