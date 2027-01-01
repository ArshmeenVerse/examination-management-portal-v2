<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Booking Management</h1>

                <p v-if="message">{{ message }}</p>

                <div v-if="selectedBooking !== null">

                    <h3>Reschedule Booking</h3>

                    <p>
                        Student: {{ selectedBooking.student_name }}
                    </p>

                    <p>
                        Examination: {{ selectedBooking.exam_name }}
                    </p>

                    <form @submit.prevent="rescheduleBooking" class="mb-4">

                        <div class="mb-3">

                            <label class="form-label">
                                Select New Slot
                            </label>

                            <select
                                v-model="selectedSlotId"
                                class="form-select"
                                required>

                                <option disabled value="">
                                    Select Slot
                                </option>

                                <option
                                    v-for="slot in availableSlots"
                                    :key="slot.slot_id"
                                    :value="slot.slot_id">

                                    {{ slot.date }} |
                                    {{ slot.start_time }} -
                                    {{ slot.end_time }} |
                                    {{ slot.examiner_name }} |
                                    Seats: {{ slot.available_seats }}

                                </option>

                            </select>

                        </div>

                        <p v-if="availableSlots.length === 0">
                            No alternative slots available.
                        </p>

                        <button
                            type="submit"
                            class="btn btn-primary"
                            :disabled="availableSlots.length === 0">

                            Reschedule

                        </button>

                        <button
                            type="button"
                            class="btn btn-secondary ms-2"
                            @click="cancelReschedule">

                            Cancel

                        </button>

                    </form>

                    <hr>

                </div>

                <h3>All Bookings</h3>
                <input
    type="text"
    v-model="search"
    class="form-control mb-3"
    placeholder="Search bookings by name or ID">

                <p v-if="bookings.length === 0">
                    No bookings available.
                </p>

                <div v-else class="table-responsive">

                    <table class="table table-bordered table-striped">

                        <thead>
                            <tr>
                                <th>Booking ID</th>
                                <th>Student ID</th>
                                <th>Student</th>
                                <th>Examination</th>
                                <th>Course</th>
                                <th>Examiner</th>
                                <th>Slot ID</th>
                                <th>Date</th>
                                <th>Time</th>
                                <th>Booking Date</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="booking in filteredBookings"
                                :key="booking.booking_id">

                                <td>{{ booking.booking_id }}</td>
                                <td>{{ booking.student_id }}</td>
                                <td>{{ booking.student_name }}</td>
                                <td>{{ booking.exam_name }}</td>
                                <td>{{ booking.course_name }}</td>
                                <td>{{ booking.examiner_name }}</td>
                                <td>{{ booking.slot_id }}</td>
                                <td>{{ booking.date }}</td>

                                <td>
                                    {{ booking.start_time }} -
                                    {{ booking.end_time }}
                                </td>

                                <td>{{ booking.booking_date }}</td>
                                <td>{{ booking.status }}</td>

                                <td>

                                    <button
                                        v-if="booking.status === 'Booked'"
                                        class="btn btn-warning btn-sm"
                                        @click="startReschedule(booking)">

                                        Reschedule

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
import { useRouter } from 'vue-router'

import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

const router = useRouter()

const bookings = ref([])
const slots = ref([])
const message = ref("")

const selectedBooking = ref(null)
const selectedSlotId = ref("")

const search = ref("")

const filteredBookings = computed(() => {

    const query = search.value.trim().toLowerCase()

    return bookings.value.filter(booking =>
        String(booking.booking_id).includes(query) ||
        String(booking.student_id).includes(query) ||
        booking.student_name.toLowerCase().includes(query) ||
        booking.exam_name.toLowerCase().includes(query) ||
        booking.examiner_name.toLowerCase().includes(query)
    )
})


async function fetchBookings() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/bookings",
        {
            method: "GET",

            headers: {
                "Authorization": `Bearer ${token}`
            }
        }
    )

    if (response.status === 401 || response.status === 403) {
        localStorage.removeItem("token")
        localStorage.removeItem("role")
        router.push('/login')
    }
    else if (!response.ok) {
        message.value = "Unable to fetch bookings"
    }
    else {
        bookings.value = await response.json()
    }
}


async function fetchSlots() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/slots",
        {
            method: "GET",

            headers: {
                "Authorization": `Bearer ${token}`
            }
        }
    )

    if (response.status === 401 || response.status === 403) {
        localStorage.removeItem("token")
        localStorage.removeItem("role")
        router.push('/login')
        return false
    }
    else if (!response.ok) {
        message.value = "Unable to fetch slots"
        return false
    }
    else {
        slots.value = await response.json()
        return true
    }
}


const availableSlots = computed(() => {

    if (selectedBooking.value === null) {
        return []
    }

    return slots.value.filter(slot =>

        slot.exam_id === selectedBooking.value.exam_id &&
        slot.slot_id !== selectedBooking.value.slot_id &&
        slot.status === "Available" &&
        slot.available_seats > 0 &&
        new Date(`${slot.date}T${slot.start_time}`) > new Date()

    )
})


async function startReschedule(booking) {

    message.value = ""

    selectedBooking.value = null
    selectedSlotId.value = ""

    if (await fetchSlots()) {
        selectedBooking.value = booking
    }
}


function cancelReschedule() {

    selectedBooking.value = null
    selectedSlotId.value = ""
}


async function rescheduleBooking() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/bookings/${selectedBooking.value.booking_id}/reschedule`,
        {
            method: "PUT",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                slot_id: selectedSlotId.value
            })
        }
    )

    if (response.status === 401 || response.status === 403) {
        localStorage.removeItem("token")
        localStorage.removeItem("role")
        router.push('/login')
        return
    }

    const data = await response.json()
    message.value = data.message

    if (response.ok) {
        cancelReschedule()
        await fetchBookings()
        await fetchSlots()
    }
}


onMounted(fetchBookings)

</script>