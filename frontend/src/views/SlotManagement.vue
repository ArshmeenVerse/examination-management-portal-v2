
<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Slot Management</h1>

                <p v-if="message">{{ message }}</p>

                <div v-if="editingSlotId !== null">

                    <h3>Reschedule Slot</h3>

                    <form @submit.prevent="rescheduleSlot" class="mb-4">

                        <div class="mb-3">
                            <label class="form-label">Date</label>
                            <input type="date"
                                   v-model="date"
                                   class="form-control" required>
                        </div>

                        <div class="mb-3">
                            <label class="form-label">Start Time</label>
                            <input type="time"
                                   v-model="start_time"
                                   class="form-control" required>
                        </div>

                        <div class="mb-3">
                            <label class="form-label">End Time</label>
                            <input type="time"
                                   v-model="end_time"
                                   class="form-control" required>
                        </div>

                        <button type="submit" class="btn btn-primary">
                            Reschedule
                        </button>

                        <button type="button"
                                class="btn btn-secondary ms-2"
                                @click="cancelEdit">

                            Cancel

                        </button>

                    </form>

                    <hr>

                </div>

                <h3>All Examination Slots</h3>

                <p v-if="slots.length === 0">
                    No examination slots available.
                </p>

                <div v-else class="table-responsive">

                    <table class="table table-bordered table-striped">

                        <thead>
                            <tr>
                                <th>Slot ID</th>
                                <th>Examination</th>
                                <th>Course</th>
                                <th>Examiner</th>
                                <th>Date</th>
                                <th>Time</th>
                                <th>Capacity</th>
                                <th>Available Seats</th>
                                <th>Status</th>
                                <th>Meeting Link</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="slot in slots"
                                :key="slot.slot_id">

                                <td>{{ slot.slot_id }}</td>
                                <td>{{ slot.exam_name }}</td>
                                <td>{{ slot.course_name }}</td>
                                <td>{{ slot.examiner_name }}</td>
                                <td>{{ slot.date }}</td>

                                <td>
                                    {{ slot.start_time }} -
                                    {{ slot.end_time }}
                                </td>

                                <td>{{ slot.capacity }}</td>
                                <td>{{ slot.available_seats }}</td>
                                <td>{{ slot.status }}</td>

                                <td>
                                    {{ slot.meeting_link || 'Not provided' }}
                                </td>

                                <td>

                                    <button
                                        v-if="slot.status !== 'Completed' &&
                                              slot.status !== 'Cancelled'"
                                        class="btn btn-warning btn-sm"
                                        @click="editSlot(slot)">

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

import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'

import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

const router = useRouter()

const slots = ref([])
const message = ref("")

const editingSlotId = ref(null)

const date = ref("")
const start_time = ref("")
const end_time = ref("")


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
    }
    else if (!response.ok) {
        message.value = "Unable to fetch slots"
    }
    else {
        slots.value = await response.json()
    }
}


function editSlot(slot) {

    editingSlotId.value = slot.slot_id

    date.value = slot.date
    start_time.value = slot.start_time
    end_time.value = slot.end_time

    message.value = ""
}


function cancelEdit() {

    editingSlotId.value = null

    date.value = ""
    start_time.value = ""
    end_time.value = ""
}


async function rescheduleSlot() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/slots/${editingSlotId.value}/reschedule`,
        {
            method: "PUT",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                date: date.value,
                start_time: start_time.value,
                end_time: end_time.value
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
        cancelEdit()
        await fetchSlots()
    }
}


onMounted(fetchSlots)

</script>
