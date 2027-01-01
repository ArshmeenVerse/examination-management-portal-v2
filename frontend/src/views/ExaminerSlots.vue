<template>
    <div class="d-flex flex-column min-vh-100">

        <ExaminerNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <ExaminerSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Slot Management</h1>

                <div v-if="message" class="alert alert-success">
                    {{ message }}
                </div>

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <div class="card mb-4">
                    <div class="card-body">

                        <h4 class="mb-3">
                            {{ editingSlotId ? 'Edit Slot' : 'Create Slot' }}
                        </h4>

                        <form @submit.prevent="saveSlot">

                            <div class="mb-3">
                                <label class="form-label">
                                    Examination
                                </label>

                                <select
                                    v-model="form.exam_id"
                                    class="form-select"
                                    :disabled="editingSlotId !== null"
                                    required>

                                    <option value="" disabled>
                                        Select Examination
                                    </option>

                                    <option
                                        v-for="exam in examinations"
                                        :key="exam.exam_id"
                                        :value="exam.exam_id"
                                        :disabled="!editingSlotId && exam.status !== 'Slot Creation'">

                                        {{ exam.exam_name }} -
                                        {{ exam.course_name }}
                                        ({{ exam.status }})

                                    </option>
                                </select>
                            </div>

                            <div class="row">

                                <div class="col-md-6 mb-3">
                                    <label class="form-label">
                                        Slot Date
                                    </label>

                                    <input type="date"
                                        v-model="form.slot_date"
                                        class="form-control"
                                        required>
                                </div>

                                <div class="col-md-6 mb-3">
                                    <label class="form-label">
                                        Maximum Capacity
                                    </label>

                                    <input type="number"
                                        v-model.number="form.max_capacity"
                                        class="form-control"
                                        min="1"
                                        required>
                                </div>

                                <div class="col-md-6 mb-3">
                                    <label class="form-label">
                                        Start Time
                                    </label>

                                    <input type="time"
                                        v-model="form.start_time"
                                        class="form-control"
                                        required>
                                </div>

                                <div class="col-md-6 mb-3">
                                    <label class="form-label">
                                        End Time
                                    </label>

                                    <input type="time"
                                        v-model="form.end_time"
                                        class="form-control"
                                        required>
                                </div>

                            </div>

                            <div class="mb-3">
                                <label class="form-label">
                                    Meeting Link (Optional)
                                </label>

                                <input type="url"
                                    v-model="form.meeting_link"
                                    class="form-control">
                            </div>

                            <button type="submit"
                                class="btn btn-primary me-2"
                                :disabled="saving">

                                {{ saving ? 'Saving...' :
                                    editingSlotId ? 'Update Slot' : 'Create Slot' }}

                            </button>

                            <button v-if="editingSlotId"
                                type="button"
                                class="btn btn-secondary"
                                :disabled="saving"
                                @click="resetForm">

                                Cancel

                            </button>

                        </form>

                    </div>
                </div>

                <h4 class="mb-3">My Slots</h4>

                <p v-if="loading">Loading slots...</p>

                <p v-else-if="slots.length === 0">
                    No slots created yet.
                </p>

                <div v-else class="table-responsive">

                    <table class="table table-bordered table-hover">

                        <thead class="table-dark">
                            <tr>
                                <th>Examination</th>
                                <th>Date</th>
                                <th>Start Time</th>
                                <th>End Time</th>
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

                                <td>{{ slot.exam_name }}</td>
                                <td>{{ slot.slot_date }}</td>
                                <td>{{ slot.start_time }}</td>
                                <td>{{ slot.end_time }}</td>
                                <td>{{ slot.max_capacity }}</td>
                                <td>{{ slot.available_seats }}</td>
                                <td>{{ slot.status }}</td>
                                <td>{{ slot.meeting_link || 'N/A' }}</td>

                                <td>
                                    <button
                                        class="btn btn-warning btn-sm mb-2"
                                        :disabled="saving || !canModify(slot)"
                                        @click="editSlot(slot)">
                                        Edit
                                    </button>

                                    <button
                                        class="btn btn-danger btn-sm"
                                        :disabled="saving || !canModify(slot)"
                                        @click="deleteSlot(slot.slot_id)">
                                        Delete
                                    </button>

                                    <button
                                        v-if="slot.status !== 'Completed' && slot.status !== 'Cancelled'"
                                        class="btn btn-success btn-sm mt-2"
                                        :disabled="saving || !canCompleteSlot(slot)"
                                        @click="completeSlot(slot.slot_id)">
                                        Complete Slot
                                    </button>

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

const examinations = ref([])
const slots = ref([])
const message = ref("")
const error = ref("")
const loading = ref(true)
const saving = ref(false)

const editingSlotId = ref(null)

const form = ref({
    exam_id: "",
    slot_date: "",
    start_time: "",
    end_time: "",
    max_capacity: 1,
    meeting_link: ""
})

function resetForm() {
    editingSlotId.value = null

    form.value = {
        exam_id: "",
        slot_date: "",
        start_time: "",
        end_time: "",
        max_capacity: 1,
        meeting_link: ""
    }
}

async function fetchExaminations() {
    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/examiner/examinations", {
            headers: {
                "Authorization": `Bearer ${token}`
            }
        }
    )

    if (response.ok) {
        examinations.value = await response.json()
    } else {
        error.value = "Failed to fetch examinations."
    }
}

async function fetchSlots() {
    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/examiner/slots", {
            headers: {
                "Authorization": `Bearer ${token}`
            }
        }
    )

    if (response.ok) {
        slots.value = await response.json()
    } else {
        error.value = "Failed to fetch slots."
    }
}

function canModify(slot) {
    const exam = examinations.value.find(
        exam => exam.exam_id === slot.exam_id
    )

    if (!exam) {
        return false
    }

    const today = new Date()

    const bookingStart = new Date(
        exam.slot_booking_start_date + "T00:00:00"
    )

    if (today >= bookingStart) {
        return false
    }

    if (["Booking Open", "Completed"].includes(exam.status)) {
        return false
    }

    if (["Cancelled", "Completed"].includes(slot.status)) {
        return false
    }

    return true
}

function editSlot(slot) {
    message.value = ""
    error.value = ""

    editingSlotId.value = slot.slot_id

    form.value = {
        exam_id: slot.exam_id,
        slot_date: slot.slot_date,
        start_time: slot.start_time,
        end_time: slot.end_time,
        max_capacity: slot.max_capacity,
        meeting_link: slot.meeting_link || ""
    }

    window.scrollTo(0, 0)
}

async function saveSlot() {
    message.value = ""
    error.value = ""
    saving.value = true

    try {
        const token = localStorage.getItem("token")

        let url = "http://127.0.0.1:5000/api/examiner/slots"
        let method = "POST"

        if (editingSlotId.value !== null) {
            url = url + "/" + editingSlotId.value
            method = "PUT"
        }

        const response = await fetch(url, {
            method: method,
            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },
            body: JSON.stringify(form.value)
        })

        const data = await response.json()

        if (response.ok) {
            message.value = data.message

            resetForm()

            await fetchSlots()

        } else {
            error.value = data.message || "Failed to save slot."
        }

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        saving.value = false
    }
}

async function deleteSlot(slotId) {
    if (!confirm("Are you sure you want to delete this slot?")) {
        return
    }

    message.value = ""
    error.value = ""
    saving.value = true

    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            `http://127.0.0.1:5000/api/examiner/slots/${slotId}`, {
                method: "DELETE",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (response.ok) {
            message.value = data.message

            if (editingSlotId.value === slotId) {
                resetForm()
            }

            await fetchSlots()

        } else {
            error.value = data.message || "Failed to delete slot."
        }

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        saving.value = false
    }
}

function canCompleteSlot(slot) {
    const slotEnd = new Date(
        slot.slot_date + "T" + slot.end_time
    )

    return new Date() >= slotEnd
}

async function completeSlot(slotId) {
    if (!confirm("Are you sure you want to complete this slot?")) {
        return
    }

    message.value = ""
    error.value = ""
    saving.value = true

    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            `http://127.0.0.1:5000/api/examiner/slots/${slotId}/complete`, {
                method: "PUT",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (response.ok) {
            message.value = data.message
            resetForm()
            await fetchSlots()
        } else {
            error.value = data.message || "Failed to complete slot."
        }

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        saving.value = false
    }
}

onMounted(async () => {
    try {
        await fetchExaminations()
        await fetchSlots()

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        loading.value = false
    }
})
</script>