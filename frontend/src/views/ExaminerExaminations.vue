<template>
    <div class="d-flex flex-column min-vh-100">

        <ExaminerNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <ExaminerSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">My Examinations</h1>

                <div v-if="message" class="alert alert-success">
                    {{ message }}
                </div>

                <p v-if="error" class="text-danger">
                    {{ error }}
                </p>

                <p v-if="loading">
                    Loading examinations...
                </p>

                <p v-else-if="examinations.length === 0">
                    No examinations assigned.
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
                                <th>Slot Creation Period</th>
                                <th>Booking Period</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr v-for="exam in examinations"
                                :key="exam.exam_id">

                                <td>{{ exam.course_name }}</td>
                                <td>{{ exam.exam_name }}</td>
                                <td>{{ exam.exam_type }}</td>
                                <td>{{ exam.duration }}</td>
                                <td>{{ exam.max_marks }}</td>

                                <td>
                                    {{ exam.slot_creation_start_date }}
                                    to
                                    {{ exam.slot_creation_end_date }}
                                </td>

                                <td>
                                    {{ exam.slot_booking_start_date }}
                                    to
                                    {{ exam.slot_booking_end_date }}
                                </td>

                                <td>{{ exam.status }}</td>

                                <td>
                                    <button
                                        v-if="exam.status === 'Closed'"
                                        class="btn btn-success btn-sm"
                                        :disabled="saving"
                                        @click="completeExamination(exam.exam_id)">
                                        Complete Exam
                                    </button>

                                    <span v-else>-</span>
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
const loading = ref(true)
const error = ref("")

const message = ref("")
const saving = ref(false)

async function fetchExaminations() {
    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            "http://127.0.0.1:5000/api/examiner/examinations", {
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

async function completeExamination(examId) {
    if (!confirm("Are you sure you want to complete this examination?")) {
        return
    }

    message.value = ""
    error.value = ""
    saving.value = true

    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            `http://127.0.0.1:5000/api/examiner/examinations/${examId}/complete`, {
                method: "PUT",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (response.ok) {
            message.value = data.message
            await fetchExaminations()
        } else {
            error.value = data.message || "Failed to complete examination."
        }

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        saving.value = false
    }
}

onMounted(fetchExaminations)
</script>