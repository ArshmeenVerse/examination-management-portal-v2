<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Examination Management</h1>

                <p v-if="message">{{ message }}</p>

                <h3>
                    {{ editingExamId === null ? 'Add Examination' : 'Edit Examination' }}
                </h3>

                <form @submit.prevent="submitExamination" class="mb-4">

                    <div class="mb-3">
                        <label class="form-label">Course</label>

                        <select v-model.number="course_id"
                                class="form-select" required>

                            <option value="" disabled>Select Course</option>

                            <option
                                v-for="course in courses.filter(c =>
                                    c.status === 'Active' ||
                                    (editingExamId !== null && c.course_id === course_id))"
                                :key="course.course_id"
                                :value="course.course_id">

                                {{ course.course_name }}

                            </option>

                        </select>
                    </div>

                    <div class="mb-3">
                        <label class="form-label">Examination Name</label>

                        <input type="text"
                               v-model="exam_name"
                               class="form-control" required>
                    </div>

                    <div class="mb-3">
                        <label class="form-label">Examination Type</label>

                        <select v-model="exam_type"
                                class="form-select" required>

                            <option value="" disabled>Select Type</option>
                            <option value="Viva">Viva</option>
                            <option value="Practical">Practical</option>
                            <option value="Project Demo">Project Demo</option>
                            <option value="Assessment">Assessment</option>

                        </select>
                    </div>

                    <div class="row mb-3">

                        <div class="col-md-6">
                            <label class="form-label">Duration (Minutes)</label>

                            <input type="number"
                                   v-model.number="duration"
                                   class="form-control"
                                   min="1" required>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Maximum Marks</label>

                            <input type="number"
                                   v-model.number="max_marks"
                                   class="form-control"
                                   min="1" required>
                        </div>

                    </div>

                    <div class="row mb-3">

                        <div class="col-md-6">
                            <label class="form-label">Slot Creation Start Date</label>

                            <input type="date"
                                   v-model="slot_creation_start_date"
                                   class="form-control" required>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Slot Creation End Date</label>

                            <input type="date"
                                   v-model="slot_creation_end_date"
                                   class="form-control" required>
                        </div>

                    </div>

                    <div class="row mb-3">

                        <div class="col-md-6">
                            <label class="form-label">Slot Booking Start Date</label>

                            <input type="date"
                                   v-model="slot_booking_start_date"
                                   class="form-control" required>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Slot Booking End Date</label>

                            <input type="date"
                                   v-model="slot_booking_end_date"
                                   class="form-control" required>
                        </div>

                    </div>

                    <button type="submit" class="btn btn-primary">

                        {{ editingExamId === null ? 'Add Examination' : 'Update Examination' }}

                    </button>

                    <button
                        v-if="editingExamId !== null"
                        type="button"
                        class="btn btn-secondary ms-2"
                        @click="cancelEdit">

                        Cancel

                    </button>

                </form>

                <hr>

                <h3>All Examinations</h3>

                <input
    type="text"
    v-model="search"
    class="form-control mb-3"
    placeholder="Search examination by name or ID">

                <div class="table-responsive">

                    <table class="table table-bordered table-striped">

                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Course</th>
                                <th>Examination</th>
                                <th>Type</th>
                                <th>Duration (min)</th>
                                <th>Max Marks</th>
                                <th>Slot Creation Period</th>
                                <th>Booking Period</th>
                                <th>Assigned Examiner</th>
                                <th>Status</th>
                                <th>Actions</th>
                                <th>Timeline Controls</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="exam in filteredExaminations"
                                :key="exam.exam_id">

                                <td>{{ exam.exam_id }}</td>

                                <td>{{ exam.course_name }}</td>

                                <td>{{ exam.exam_name }}</td>

                                <td>{{ exam.exam_type }}</td>

                                <td>{{ exam.duration }}</td>

                                <td>{{ exam.max_marks }}</td>

                                <td>
                                    {{ exam.slot_creation_start_date }} to
                                    {{ exam.slot_creation_end_date }}
                                </td>

                                <td>
                                    {{ exam.slot_booking_start_date }} to
                                    {{ exam.slot_booking_end_date }}
                                </td>

                                <td>
                                    {{ getExaminerName(exam.examiner_id) }}
                                </td>

                                <td>{{ exam.status }}</td>

                                <td>
                                    <button
                                        class="btn btn-warning btn-sm me-2"
                                        @click="editExamination(exam)">

                                        Edit

                                    </button>

                                    <button
                                        class="btn btn-danger btn-sm"
                                        @click="deleteExamination(exam.exam_id)">

                                        Delete

                                    </button>
                                    <RouterLink
                                        :to="`/admin/examinations/${exam.exam_id}/rubrics`"
                                        class="btn btn-primary btn-sm me-2">

                                        Manage Rubrics

                                    </RouterLink>
                                    <button
    v-if="assigningExamId !== exam.exam_id"
    class="btn btn-primary btn-sm mt-2"
    @click="startAssignment(exam)">

    {{ exam.examiner_id === null
        ? 'Assign Examiner'
        : 'Change Examiner' }}

</button>

<form
    v-if="assigningExamId === exam.exam_id"
    @submit.prevent="assignExaminer(exam.exam_id)"
    class="mt-2">

    <select
        v-model="selectedExaminerId"
        class="form-select mb-2"
        required>

        <option disabled value="">
            Select Examiner
        </option>

        <option
            v-for="examiner in examiners.filter(e => e.status === 'Approved')"
            :key="examiner.examiner_id"
            :value="examiner.examiner_id">

            {{ examiner.name }}

        </option>

    </select>

    <button type="submit" class="btn btn-success btn-sm me-2">
        Save
    </button>

    <button
        type="button"
        class="btn btn-secondary btn-sm"
        @click="cancelAssignment">

        Cancel

    </button>

</form>
                                </td>
                                <td>

    <button
        v-if="exam.status !== 'Completed' && exam.status !== 'Slot Creation'"
        class="btn btn-success btn-sm mb-2"
        @click="manageTimeline(exam.exam_id, 'open_slot_creation')">

        Open Slot Creation

    </button>

    <button
        v-if="exam.status === 'Slot Creation'"
        class="btn btn-danger btn-sm mb-2"
        @click="manageTimeline(exam.exam_id, 'close_slot_creation')">

        Close Slot Creation

    </button>

    <button
        v-if="exam.status !== 'Completed' && exam.status !== 'Booking Open'"
        class="btn btn-success btn-sm mb-2"
        @click="manageTimeline(exam.exam_id, 'open_booking')">

        Open Booking

    </button>

    <button
        v-if="exam.status === 'Booking Open'"
        class="btn btn-danger btn-sm mb-2"
        @click="manageTimeline(exam.exam_id, 'close_booking')">

        Close Booking

    </button>
    <button
    v-if="exam.status === 'Completed' && !exam.results_published"
    class="btn btn-success btn-sm mb-2"
    @click="publishResults(exam.exam_id)">

    Publish Results

</button>

<span
    v-if="exam.results_published"
    class="badge bg-success">

    Results Published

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
import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'

const examiners = ref([])

const assigningExamId = ref(null)
const selectedExaminerId = ref("")

const router = useRouter()

const examinations = ref([])
const message = ref("")

const search = ref("")

const filteredExaminations = computed(() => {

    const query = search.value.trim().toLowerCase()

    return examinations.value.filter(exam =>
        exam.exam_name.toLowerCase().includes(query) ||
        String(exam.exam_id).includes(query)
    )
})

const courses = ref([])

const course_id = ref("")
const exam_name = ref("")
const exam_type = ref("")
const duration = ref("")
const max_marks = ref("")

const slot_creation_start_date = ref("")
const slot_creation_end_date = ref("")
const slot_booking_start_date = ref("")
const slot_booking_end_date = ref("")

const editingExamId = ref(null)

async function fetchExaminations() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/examinations",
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
        message.value = "Unable to fetch examinations"
    }
    else {
        examinations.value = await response.json()
    }
}

async function fetchCourses() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/courses",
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
        message.value = "Unable to fetch courses"
    }
    else {
        courses.value = await response.json()
    }
}

async function addExamination() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/examinations",
        {
            method: "POST",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                course_id: course_id.value,
                exam_name: exam_name.value,
                exam_type: exam_type.value,
                duration: duration.value,
                max_marks: max_marks.value,
                slot_creation_start_date: slot_creation_start_date.value,
                slot_creation_end_date: slot_creation_end_date.value,
                slot_booking_start_date: slot_booking_start_date.value,
                slot_booking_end_date: slot_booking_end_date.value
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

        course_id.value = ""
        exam_name.value = ""
        exam_type.value = ""
        duration.value = ""
        max_marks.value = ""

        slot_creation_start_date.value = ""
        slot_creation_end_date.value = ""
        slot_booking_start_date.value = ""
        slot_booking_end_date.value = ""

        await fetchExaminations()
    }
}

onMounted(fetchCourses)
onMounted(fetchExaminations)

function editExamination(exam) {

    editingExamId.value = exam.exam_id

    course_id.value = exam.course_id
    exam_name.value = exam.exam_name
    exam_type.value = exam.exam_type
    duration.value = exam.duration
    max_marks.value = exam.max_marks

    slot_creation_start_date.value = exam.slot_creation_start_date
    slot_creation_end_date.value = exam.slot_creation_end_date
    slot_booking_start_date.value = exam.slot_booking_start_date
    slot_booking_end_date.value = exam.slot_booking_end_date

    message.value = ""
}

function cancelEdit() {

    editingExamId.value = null

    course_id.value = ""
    exam_name.value = ""
    exam_type.value = ""
    duration.value = ""
    max_marks.value = ""

    slot_creation_start_date.value = ""
    slot_creation_end_date.value = ""
    slot_booking_start_date.value = ""
    slot_booking_end_date.value = ""

    message.value = ""
}

async function updateExamination() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examinations/${editingExamId.value}`,
        {
            method: "PUT",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                course_id: course_id.value,
                exam_name: exam_name.value,
                exam_type: exam_type.value,
                duration: duration.value,
                max_marks: max_marks.value,
                slot_creation_start_date: slot_creation_start_date.value,
                slot_creation_end_date: slot_creation_end_date.value,
                slot_booking_start_date: slot_booking_start_date.value,
                slot_booking_end_date: slot_booking_end_date.value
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
        message.value = data.message
        await fetchExaminations()
    }
}

function submitExamination() {

    if (editingExamId.value === null) {
        addExamination()
    }
    else {
        updateExamination()
    }
}

async function deleteExamination(exam_id) {

    if (!confirm("Are you sure you want to delete this examination?")) {
        return
    }

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examinations/${exam_id}`,
        {
            method: "DELETE",
            headers: {
                "Authorization": `Bearer ${token}`
            }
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

        if (editingExamId.value === exam_id) {
            cancelEdit()
            message.value = data.message
        }

        await fetchExaminations()
    }
}

async function fetchExaminers() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/examiners",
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
        message.value = "Unable to fetch examiners"
    }
    else {
        examiners.value = await response.json()
    }
}

onMounted(fetchExaminers)

function getExaminerName(examiner_id) {

    const examiner = examiners.value.find(
        e => e.examiner_id === examiner_id
    )

    if (examiner) {
        return examiner.name
    }

    return "Not assigned"
}

function startAssignment(exam) {

    assigningExamId.value = exam.exam_id
    selectedExaminerId.value = exam.examiner_id ?? ""
    message.value = ""
}


function cancelAssignment() {

    assigningExamId.value = null
    selectedExaminerId.value = ""
}

async function assignExaminer(exam_id) {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examinations/${exam_id}/assign-examiner`,
        {
            method: "PUT",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                examiner_id: selectedExaminerId.value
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
        cancelAssignment()
        await fetchExaminations()
    }
}

async function manageTimeline(exam_id, action) {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examinations/${exam_id}/timeline`,
        {
            method: "PUT",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                action: action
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
        await fetchExaminations()
    }
}

async function publishResults(exam_id) {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examinations/${exam_id}/publish`,
        {
            method: "PUT",
            headers: {
                "Authorization": `Bearer ${token}`
            }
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
        await fetchExaminations()
    }
}
</script>