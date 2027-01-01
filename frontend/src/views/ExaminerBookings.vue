<template>
    <div class="d-flex flex-column min-vh-100">

        <ExaminerNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <ExaminerSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Booked Students</h1>

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <p v-else-if="loading">
                    Loading bookings...
                </p>

                <p v-else-if="bookings.length === 0">
                    No student bookings found.
                </p>

                <div v-else class="table-responsive">

                    <table class="table table-bordered table-hover">

                        <thead class="table-dark">
                            <tr>
                                <th>Student Name</th>
                                <th>Email</th>
                                <th>Course</th>
                                <th>Examination</th>
                                <th>Slot Date</th>
                                <th>Slot Time</th>
                                <th>Booking Status</th>
                                <th>Evaluation Status</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="booking in bookings"
                                :key="booking.booking_id">

                                <td>{{ booking.student_name }}</td>
                                <td>{{ booking.student_email }}</td>
                                <td>{{ booking.course_name }}</td>
                                <td>{{ booking.exam_name }}</td>
                                <td>{{ booking.slot_date }}</td>

                                <td>
                                    {{ booking.start_time }}
                                    to
                                    {{ booking.end_time }}
                                </td>

                                <td>{{ booking.booking_status }}</td>

                                <td>
                                    <span
                                        class="badge"
                                        :class="booking.evaluation_status === 'Completed'
                                            ? 'bg-success'
                                            : 'bg-warning text-dark'">

                                        {{ booking.evaluation_status }}

                                    </span>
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
import { ref, onMounted } from 'vue'
import ExaminerNavbar from '../components/ExaminerNavbar.vue'
import ExaminerSidebar from '../components/ExaminerSidebar.vue'

const bookings = ref([])
const loading = ref(true)
const error = ref("")

async function fetchBookings() {
    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            "http://127.0.0.1:5000/api/examiner/bookings", {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        if (response.ok) {
            bookings.value = await response.json()
        } else {
            error.value = "Failed to fetch bookings."
        }

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        loading.value = false
    }
}

onMounted(fetchBookings)
</script>