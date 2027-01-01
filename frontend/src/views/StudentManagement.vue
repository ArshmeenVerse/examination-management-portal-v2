
<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Student Management</h1>

                <p v-if="message">{{ message }}</p>

                <h3>All Students</h3>

                <input
                    type="text"
                    v-model="search"
                    class="form-control mb-3"
                    placeholder="Search student by name or ID">

                <div class="table-responsive">

                    <table class="table table-bordered table-striped">

                        <thead>
                            <tr>
                                <th>Student ID</th>
                                <th>Name</th>
                                <th>Email</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="student in filteredStudents"
                                :key="student.student_id">

                                <td>{{ student.student_id }}</td>
                                <td>{{ student.name }}</td>
                                <td>{{ student.email }}</td>

                                <td>
                                    <button
                                        class="btn btn-primary btn-sm"
                                        @click="viewHistory(student.student_id)">

                                        View History

                                    </button>
                                </td>

                            </tr>

                        </tbody>

                    </table>

                </div>

                <div v-if="selectedStudent !== null" class="mt-4">

                    <hr>

                    <div class="d-flex justify-content-between align-items-center mb-3">

                        <h3>
                            Booking History — {{ selectedStudent.student_name }}
                        </h3>

                        <button
                            class="btn btn-secondary btn-sm"
                            @click="closeHistory">

                            Close

                        </button>

                    </div>

                    <p v-if="history.length === 0">
                        No booking history available.
                    </p>

                    <div v-else class="table-responsive">

                        <table class="table table-bordered table-striped">

                            <thead>
                                <tr>
                                    <th>Booking ID</th>
                                    <th>Examination</th>
                                    <th>Course</th>
                                    <th>Examiner</th>
                                    <th>Slot ID</th>
                                    <th>Date</th>
                                    <th>Time</th>
                                    <th>Booking Date</th>
                                    <th>Status</th>
                                </tr>
                            </thead>

                            <tbody>

                                <tr v-for="booking in history"
                                    :key="booking.booking_id">

                                    <td>{{ booking.booking_id }}</td>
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

import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'

import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

const router = useRouter()

const students = ref([])
const history = ref([])
const selectedStudent = ref(null)
const message = ref("")

const search = ref("")


const filteredStudents = computed(() => {

    const query = search.value.trim().toLowerCase()

    return students.value.filter(student =>
        student.name.toLowerCase().includes(query) ||
        String(student.student_id).includes(query)
    )
})


async function fetchStudents() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/students",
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
        message.value = "Unable to fetch students"
    }
    else {
        students.value = await response.json()
    }
}


async function viewHistory(student_id) {

    const token = localStorage.getItem("token")

    message.value = ""
    selectedStudent.value = null
    history.value = []

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/students/${student_id}/history`,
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
        return
    }

    const data = await response.json()

    if (response.ok) {
        selectedStudent.value = data
        history.value = data.history
    }
    else {
        message.value = data.message
    }
}


function closeHistory() {

    selectedStudent.value = null
    history.value = []
}


onMounted(fetchStudents)

</script>
