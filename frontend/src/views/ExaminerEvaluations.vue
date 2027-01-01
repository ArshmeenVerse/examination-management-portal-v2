<template>
    <div class="d-flex flex-column min-vh-100">

        <ExaminerNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <ExaminerSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Evaluations</h1>

                <div v-if="message" class="alert alert-success">
                    {{ message }}
                </div>

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <p v-if="loading">Loading bookings...</p>

                <p v-else-if="bookings.length === 0">
                    No student bookings found.
                </p>

                <div v-else class="card mb-4">
                    <div class="card-body">

                        <label class="form-label">
                            Select Student Booking
                        </label>

                        <select
                            v-model="selectedBookingId"
                            @change="fetchEvaluation"
                            class="form-select"
                            :disabled="saving">

                            <option value="" disabled>
                                Select Student
                            </option>

                            <option
                                v-for="booking in bookings"
                                :key="booking.booking_id"
                                :value="booking.booking_id">

                                {{ booking.student_name }} -
                                {{ booking.exam_name }}
                                ({{ booking.slot_date }})
                                - {{ booking.evaluation_status }}

                            </option>

                        </select>

                    </div>
                </div>

                <div v-if="details" class="card">

                    <div class="card-body">

                        <h4 class="mb-3">
                            Evaluation Details
                        </h4>

                        <p>
                            <strong>Student:</strong>
                            {{ details.student_name }}
                        </p>

                        <p>
                            <strong>Examination:</strong>
                            {{ details.exam_name }}
                        </p>

                        <p>
                            <strong>Maximum Marks:</strong>
                            {{ details.max_marks }}
                        </p>

                        <div
                            v-if="details.evaluation"
                            class="alert alert-success">

                            <span v-if="details.evaluation.status === 'Published'">
                                Results have been published.
                                Marks cannot be modified.
                            </span>

                            <span v-else>
                                Evaluation already submitted.
                                You can update marks before result publication.
                            </span>

                        </div>

                        <div
                            v-else-if="details.slot_status !== 'Completed'"
                            class="alert alert-warning">

                            The slot must be completed before evaluation.

                        </div>

                        <p v-if="details.rubrics.length === 0">
                            No rubrics defined for this examination.
                        </p>

                        <form v-else @submit.prevent="submitEvaluation">

                            <div class="table-responsive">

                                <table class="table table-bordered">

                                    <thead class="table-dark">
                                        <tr>
                                            <th>Criterion</th>
                                            <th>Description</th>
                                            <th>Maximum Marks</th>
                                            <th>Weightage</th>
                                            <th>Marks Obtained</th>
                                        </tr>
                                    </thead>

                                    <tbody>

                                        <tr
                                            v-for="rubric in details.rubrics"
                                            :key="rubric.rubric_id">

                                            <td>
                                                {{ rubric.criterion_name }}
                                            </td>

                                            <td>
                                                {{ rubric.description || 'N/A' }}
                                            </td>

                                            <td>{{ rubric.max_marks }}</td>

                                            <td>{{ rubric.weightage }}%</td>

                                            <td>
                                                <input
                                                    type="number"
                                                    class="form-control"
                                                    v-model.number="marks[rubric.rubric_id]"
                                                    min="0"
                                                    :max="rubric.max_marks"
                                                    step="1"
                                                    :disabled="!canEvaluate || saving"
                                                    required>
                                            </td>

                                        </tr>

                                    </tbody>

                                </table>

                            </div>

                            <h5 class="mb-3">
                                Total Marks:
                                {{ totalMarks }} / {{ details.max_marks }}
                            </h5>

                            <div class="mb-3">

                                <label class="form-label">
                                    Remarks
                                </label>

                                <textarea
                                    v-model="remarks"
                                    class="form-control"
                                    rows="3"
                                    maxlength="100"
                                    :disabled="!canEvaluate || saving">
                                </textarea>

                            </div>

                            <button
                                v-if="canEvaluate"
                                type="submit"
                                class="btn btn-primary"
                                :disabled="saving">

                                {{ saving ? 'Saving...' :
                                    (details.evaluation ?
                                        'Update Evaluation' :
                                        'Submit Evaluation') }}

                            </button>

                        </form>

                    </div>
                </div>

            </div>
        </div>
    </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import ExaminerNavbar from '../components/ExaminerNavbar.vue'
import ExaminerSidebar from '../components/ExaminerSidebar.vue'

const bookings = ref([])
const selectedBookingId = ref("")
const details = ref(null)

const marks = ref({})
const remarks = ref("")

const message = ref("")
const error = ref("")
const loading = ref(true)
const saving = ref(false)

const totalMarks = computed(() => {
    let total = 0

    for (const value of Object.values(marks.value)) {
        total += Number(value) || 0
    }

    return total
})

const canEvaluate = computed(() => {
    return details.value !== null &&
        details.value.slot_status === "Completed" &&
        (
            details.value.evaluation === null ||
            details.value.evaluation.status === "Completed"
        )
})

async function fetchBookings() {
    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/examiner/bookings", {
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
}

async function fetchEvaluation() {
    error.value = ""
    message.value = ""
    details.value = null
    marks.value = {}
    remarks.value = ""

    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            `http://127.0.0.1:5000/api/examiner/evaluations/${selectedBookingId.value}`, {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (response.ok) {

            details.value = data

            for (const rubric of data.rubrics) {
                marks.value[rubric.rubric_id] = ""
            }

            if (data.evaluation) {

                remarks.value = data.evaluation.remarks || ""

                for (const score of data.evaluation.scores) {
                    marks.value[score.rubric_id] = score.marks_obtained
                }
            }

        } else {
            error.value = data.message || "Failed to fetch evaluation."
        }

    } catch (err) {
        error.value = "Unable to connect to the server."
    }
}

async function submitEvaluation() {
    message.value = ""
    error.value = ""

    if (!canEvaluate.value || saving.value) {
        return
    }

    const scores = []

    for (const rubric of details.value.rubrics) {

        const value = marks.value[rubric.rubric_id]

        if (value === "" ||
            !Number.isInteger(value) ||
            value < 0 ||
            value > rubric.max_marks) {

            error.value = "Invalid marks for " + rubric.criterion_name
            return
        }

        scores.push({
            rubric_id: rubric.rubric_id,
            marks_obtained: value
        })
    }

    saving.value = true

    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            `http://127.0.0.1:5000/api/examiner/evaluations/${selectedBookingId.value}`, {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    scores: scores,
                    remarks: remarks.value
                })
            }
        )

        const data = await response.json()

        if (response.ok) {

            await fetchBookings()
            await fetchEvaluation()

            message.value = data.message

        } else {
            error.value = data.message || "Failed to submit evaluation."
        }

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        saving.value = false
    }
}

onMounted(async () => {
    try {
        await fetchBookings()

    } catch (err) {
        error.value = "Unable to connect to the server."

    } finally {
        loading.value = false
    }
})
</script>