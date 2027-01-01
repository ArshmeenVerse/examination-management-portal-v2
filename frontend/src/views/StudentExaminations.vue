<template>
    <div class="d-flex flex-column min-vh-100">

        <StudentNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <StudentSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Available Examinations</h1>

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <div v-if="successMessage" class="alert alert-success">
                    {{ successMessage }}
                </div>

                <div class="row g-3 mb-4">

                    <div class="col-md-4">
                        <input
                            type="text"
                            class="form-control"
                            placeholder="Search examinations..."
                            v-model="search">
                    </div>

                    <div class="col-md-4">
                        <select class="form-select" v-model="selectedCourse">

                            <option value="">All Courses</option>

                            <option v-for="course in courses"
                                :key="course"
                                :value="course">
                                {{ course }}
                            </option>

                        </select>
                    </div>

                    <div class="col-md-4">
                        <select class="form-select" v-model="selectedType">

                            <option value="">All Types</option>
                            <option value="Viva">Viva</option>
                            <option value="Practical">Practical</option>
                            <option value="Project Demo">Project Demo</option>
                            <option value="Assessment">Assessment</option>

                        </select>
                    </div>

                </div>

                <p v-if="loading">Loading examinations...</p>

                <p v-else-if="filteredExaminations.length === 0">
                    No available examinations found.
                </p>

                <div v-else class="table-responsive">

                    <table class="table table-bordered table-hover">

                        <thead class="table-dark">
                            <tr>
                                <th>Course</th>
                                <th>Examination</th>
                                <th>Type</th>
                                <th>Duration (min)</th>
                                <th>Max Marks</th>
                                <th>Booking Deadline</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="exam in filteredExaminations"
                                :key="exam.exam_id">

                                <td>{{ exam.course_name }}</td>
                                <td>{{ exam.exam_name }}</td>
                                <td>{{ exam.exam_type }}</td>
                                <td>{{ exam.duration }}</td>
                                <td>{{ exam.max_marks }}</td>
                                <td>{{ exam.slot_booking_end_date }}</td>

                                <td>
                                    <button
                                        class="btn btn-primary btn-sm"
                                        @click="selectedExam = exam">
                                        View Slots
                                    </button>
                                </td>

                            </tr>

                        </tbody>
                    </table>

                </div>

                <div v-if="selectedExam" class="mt-4">

                    <div class="d-flex justify-content-between mb-3">

                        <h3>{{ selectedExam.exam_name }} - Slots</h3>

                        <button
                            class="btn btn-secondary btn-sm"
                            @click="selectedExam = null">
                            Close
                        </button>

                    </div>

                    <p v-if="selectedExam.slots.length === 0">
                        No examination slots found.
                    </p>

                    <div v-else class="table-responsive">

                        <table class="table table-bordered table-hover">

                            <thead class="table-dark">
                                <tr>
                                    <th>Examiner</th>
                                    <th>Date</th>
                                    <th>Start Time</th>
                                    <th>End Time</th>
                                    <th>Available Seats</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>

                                <tr v-for="slot in selectedExam.slots"
                                    :key="slot.slot_id">

                                    <td>{{ slot.examiner_name }}</td>
                                    <td>{{ slot.date }}</td>
                                    <td>{{ slot.start_time }}</td>
                                    <td>{{ slot.end_time }}</td>
                                    <td>{{ slot.available_seats }}</td>

                                    <td>
                                        <span class="badge"
                                            :class="slot.status === 'Available'
                                                && slot.available_seats > 0
                                                ? 'bg-success'
                                                : 'bg-danger'">

                                            {{ slot.available_seats <= 0 ? 'Full' : slot.status }}

                                        </span>
                                    </td>

                                    <td>
                                        <button
                                            class="btn btn-primary btn-sm"
                                            :disabled="bookingInProgress ||
                                                slot.status !== 'Available' ||
                                                slot.available_seats <= 0"
                                            @click="bookSlot(selectedExam.exam_id, slot.slot_id)">
                                            Book
                                        </button>
                                    </td>

                                </tr>

                            </tbody>
                        </table>

                    </div>

                </div>

            </div>
        </div>
    </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import StudentNavbar from '../components/StudentNavbar.vue'
import StudentSidebar from '../components/StudentSidebar.vue'

const examinations = ref([])
const selectedExam = ref(null)

const search = ref('')
const selectedCourse = ref('')
const selectedType = ref('')

const error = ref('')
const loading = ref(true)

const successMessage = ref('')
const bookingInProgress = ref(false)

const courses = computed(() => {
    return [...new Set(
        examinations.value.map(exam => exam.course_name)
    )]
})

const filteredExaminations = computed(() => {

    const keyword = search.value.trim().toLowerCase()

    return examinations.value.filter(exam => {

        const matchesSearch =
            exam.exam_name.toLowerCase().includes(keyword) ||
            exam.course_name.toLowerCase().includes(keyword) ||
            exam.course_code.toLowerCase().includes(keyword)

        const matchesCourse =
            !selectedCourse.value ||
            exam.course_name === selectedCourse.value

        const matchesType =
            !selectedType.value ||
            exam.exam_type === selectedType.value

        return matchesSearch && matchesCourse && matchesType
    })
})

watch([search, selectedCourse, selectedType], () => {
    selectedExam.value = null
})

async function fetchExaminations() {

    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            "http://127.0.0.1:5000/api/student/examinations", {
                method: "GET",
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

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        loading.value = false
    }
}

async function bookSlot(examId, slotId) {

    error.value = ''
    successMessage.value = ''
    bookingInProgress.value = true

    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            "http://127.0.0.1:5000/api/student/bookings", {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    exam_id: examId,
                    slot_id: slotId
                })
            }
        )

        const data = await response.json()

        if (response.ok) {
            successMessage.value = data.message
        } else {
            error.value = data.message
        }

        await fetchExaminations()

        if (selectedExam.value) {
            selectedExam.value = examinations.value.find(
                exam => exam.exam_id === selectedExam.value.exam_id
            ) || null
        }

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        bookingInProgress.value = false
    }
}

onMounted(fetchExaminations)
</script>