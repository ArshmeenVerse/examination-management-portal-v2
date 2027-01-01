<template>
    <div class="d-flex flex-column min-vh-100">

        <StudentNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <StudentSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">My Bookings</h1>

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <div v-if="successMessage" class="alert alert-success">
                    {{ successMessage }}
                </div>

                <div class="mb-4">

                    <button
                        class="btn me-2"
                        :class="selectedView === 'all'
                            ? 'btn-primary'
                            : 'btn-outline-primary'"
                        @click="selectedView = 'all'">
                        Booking History
                    </button>

                    <button
                        class="btn"
                        :class="selectedView === 'upcoming'
                            ? 'btn-primary'
                            : 'btn-outline-primary'"
                        @click="selectedView = 'upcoming'">
                        Upcoming Schedule
                    </button>

                </div>

                <p v-if="loading">Loading bookings...</p>

                <p v-else-if="filteredBookings.length === 0">
                    No bookings found.
                </p>

                <div v-else class="table-responsive">

                    <table class="table table-bordered table-hover">

                        <thead class="table-dark">
                            <tr>
                                <th>Course</th>
                                <th>Examination</th>
                                <th>Examiner</th>
                                <th>Date</th>
                                <th>Time</th>
                                <th>Exam Status</th>
                                <th>Booking Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="booking in filteredBookings"
                                :key="booking.booking_id">

                                <td>{{ booking.course_name }}</td>

                                <td>{{ booking.exam_name }}</td>

                                <td>{{ booking.examiner_name }}</td>

                                <td>{{ booking.slot_date }}</td>

                                <td>
                                    {{ booking.start_time }}
                                    -
                                    {{ booking.end_time }}
                                </td>

                                <td>{{ booking.exam_status }}</td>

                                <td>
                                    <span class="badge"
                                        :class="{
                                            'bg-primary':
                                                booking.booking_status === 'Booked',
                                            'bg-danger':
                                                booking.booking_status === 'Cancelled',
                                            'bg-success':
                                                booking.booking_status === 'Completed'
                                        }">

                                        {{ booking.booking_status }}

                                    </span>
                                </td>

                                <td>
                                    <button
                                        v-if="booking.can_cancel"
                                        class="btn btn-danger btn-sm"
                                        :disabled="cancelling"
                                        @click="cancelBooking(booking.booking_id)">
                                        Cancel
                                    </button>

                                    <span v-else>—</span>
                                </td>

                            </tr>

                        </tbody>

                    </table>

                </div>

            </div>
        </div>
    </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import StudentNavbar from '../components/StudentNavbar.vue'
import StudentSidebar from '../components/StudentSidebar.vue'

const bookings = ref([])
const selectedView = ref('all')

const error = ref('')
const successMessage = ref('')
const loading = ref(true)
const cancelling = ref(false)

const token = localStorage.getItem("token")

const filteredBookings = computed(() => {

    if (selectedView.value === 'upcoming') {

        return bookings.value
            .filter(booking => booking.is_upcoming)
            .sort((a, b) =>
                (a.slot_date + a.start_time).localeCompare(
                    b.slot_date + b.start_time
                )
            )
    }

    return bookings.value
})

async function fetchBookings() {

    try {
        const response = await fetch(
            "http://127.0.0.1:5000/api/student/bookings", {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (response.ok) {
            bookings.value = data
        } else {
            error.value = data.message || "Failed to fetch bookings"
        }

    } catch (err) {
        error.value = "Unable to connect to the server"

    } finally {
        loading.value = false
    }
}

async function cancelBooking(bookingId) {

    if (!confirm("Are you sure you want to cancel this booking?")) {
        return
    }

    error.value = ''
    successMessage.value = ''
    cancelling.value = true

    try {
        const response = await fetch(
            `http://127.0.0.1:5000/api/student/bookings/${bookingId}/cancel`, {
                method: "PUT",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (response.ok) {
            successMessage.value = data.message
        } else {
            error.value = data.message || "Cancellation failed"
        }

        await fetchBookings()

    } catch (err) {
        error.value = "Unable to connect to the server"

    } finally {
        cancelling.value = false
    }
}

onMounted(fetchBookings)
</script>