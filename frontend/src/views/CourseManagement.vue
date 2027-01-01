<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Course Management</h1>
                <div v-if="message" class="alert alert-info">
                    {{ message }}
                </div>

                <div class="card mb-4">
    <div class="card-body">

        <h3 class="mb-3" v-if="editingCourseId === null">
            Add Course
        </h3>

        <h3 class="mb-3" v-else>
            Edit Course
        </h3>

        <form @submit.prevent="submitCourse">

            <div class="row">

                <div class="col-md-6 mb-3">
                    <label class="form-label">Course Code</label>
                    <input type="text" class="form-control"
                        v-model="course_code" required>
                </div>

                <div class="col-md-6 mb-3">
                    <label class="form-label">Course Name</label>
                    <input type="text" class="form-control"
                        v-model="course_name" required>
                </div>

            </div>

            <div class="mb-3">
                <label class="form-label">Description </label>
                <textarea class="form-control"
                    v-model="description"></textarea>
            </div>

            <div class="mb-3" v-if="editingCourseId !== null">
                <label class="form-label">Status</label>
                <select class="form-select" v-model="status">
                    <option value="Active">Active</option>
                    <option value="Inactive">Inactive</option>
                </select>
            </div>

            <button v-if="editingCourseId === null"
                type="submit" class="btn btn-primary">
                Add Course
            </button>

            <button v-else
                type="submit" class="btn btn-primary">
                Update Course
            </button>

            <button v-if="editingCourseId !== null"
                type="button" class="btn btn-secondary ms-2"
                @click="cancelEdit">
                Cancel
            </button>

        </form>

    </div>
</div>

                <h3>Existing Courses</h3>

                <table class="table table-bordered table-hover">
                    <thead class="table-dark">
                        <tr>
                            <th>Course ID</th>
                            <th>Course Code</th>
                            <th>Course Name</th>
                            <th>Description</th>
                            <th>Status</th>
                            <th>Actions</th>
                        </tr>
                    </thead>

                    <tbody>
                        <tr v-for="course in courses" :key="course.course_id">
                            <td>{{ course.course_id }}</td>
                            <td>{{ course.course_code }}</td>
                            <td>{{ course.course_name }}</td>
                            <td>{{ course.description }}</td>
                            <td>{{ course.status }}</td>
                            <td>
                            <button class="btn btn-warning btn-sm"
                                @click="editCourse(course)">
                                Edit
                            </button>

                            <button class="btn btn-danger btn-sm ms-2"
                                @click="deleteCourse(course.course_id)">
                                Delete
                            </button>
                            </td>
                        </tr>
                    </tbody>
                </table>

            </div>
        </div>
    </div>
</template>
<script setup>
import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const courses = ref([])
const message = ref("")

const course_code = ref("")
const course_name = ref("")
const description = ref("")

const editingCourseId = ref(null)
const status = ref("Active")

async function fetchCourses() {

    const token = localStorage.getItem("token")

    const response = await fetch("http://127.0.0.1:5000/api/admin/courses", {
        method: "GET",
        headers: {
            "Authorization": `Bearer ${token}`
        }
    })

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

onMounted(fetchCourses)

async function addCourse() {

    const token = localStorage.getItem("token")

    const response = await fetch("http://127.0.0.1:5000/api/admin/courses", {
        method: "POST",
        headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            course_code: course_code.value,
            course_name: course_name.value,
            description: description.value
        })
    })

    if (response.status === 401 || response.status === 403) {
        localStorage.removeItem("token")
        localStorage.removeItem("role")
        router.push('/login')
        return
    }

    const data = await response.json()
    message.value = data.message

    if (response.ok) {
        course_code.value = ""
        course_name.value = ""
        description.value = ""

        await fetchCourses()
    }
}

function editCourse(course) {
    editingCourseId.value = course.course_id
    course_code.value = course.course_code
    course_name.value = course.course_name
    description.value = course.description
    status.value = course.status
}

function cancelEdit() {
    editingCourseId.value = null
    course_code.value = ""
    course_name.value = ""
    description.value = ""
    status.value = "Active"
    message.value = ""
}

async function updateCourse() {

    const token = localStorage.getItem("token")

    const response = await fetch(`http://127.0.0.1:5000/api/admin/courses/${editingCourseId.value}`,{
        method: "PUT",
        headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            course_code: course_code.value,
            course_name: course_name.value,
            description: description.value,
            status: status.value
        })
    })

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

        await fetchCourses()
    }

}

function submitCourse() {
    if(editingCourseId.value === null){
        addCourse()
    }
    else{
        updateCourse()
    }
}

async function deleteCourse(course_id) {

    if (!confirm("Are you sure you want to delete this course?")) {
        return
    }

    const token = localStorage.getItem("token")

    const response = await fetch(`http://127.0.0.1:5000/api/admin/courses/${course_id}`, {
        method: "DELETE",
        headers: {
            "Authorization": `Bearer ${token}`
        }
    })

    if (response.status === 401 || response.status === 403) {
        localStorage.removeItem("token")
        localStorage.removeItem("role")
        router.push('/login')
        return
    }

    const data = await response.json()
    message.value = data.message

    if (response.ok) {

        if (editingCourseId.value === course_id) {
            cancelEdit()
            message.value = data.message
        }

        await fetchCourses()
    }
}
</script>