<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Examiner Management</h1>

                <p v-if="message">{{ message }}</p>

                <h3>Add Examiner</h3>

                <form @submit.prevent="addExaminer" class="mb-4">

                    <div class="mb-3">
                        <label class="form-label">Name</label>
                        <input type="text"
                               v-model="name"
                               class="form-control" required>
                    </div>

                    <div class="mb-3">
                        <label class="form-label">Email</label>
                        <input type="email"
                               v-model="email"
                               class="form-control" required>
                    </div>

                    <div class="mb-3">
                        <label class="form-label">Password</label>
                        <input type="password"
                               v-model="password"
                               class="form-control" required>
                    </div>

                    <div class="mb-3">
                        <label class="form-label">Contact Details</label>
                        <input type="text"
                               v-model="contact_details"
                               class="form-control" required>
                    </div>

                    <div class="mb-3">
                        <label class="form-label">Department</label>
                        <input type="text"
                               v-model="department"
                               class="form-control" required>
                    </div>

                    <button type="submit" class="btn btn-primary">
                        Add Examiner
                    </button>

                </form>

                <hr>

                <h3>All Examiners</h3>
                <input
    type="text"
    v-model="search"
    class="form-control mb-3"
    placeholder="Search examiner by name or ID">

                <div class="table-responsive">

                    <table class="table table-bordered table-striped">

                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Name</th>
                                <th>Email</th>
                                <th>Contact Details</th>
                                <th>Department</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="examiner in filteredExaminers"
                                :key="examiner.examiner_id">

                                <td>{{ examiner.examiner_id }}</td>
                                <td>{{ examiner.name }}</td>
                                <td>{{ examiner.email }}</td>
                                <td>{{ examiner.contact_details }}</td>
                                <td>{{ examiner.department }}</td>
                                <td>{{ examiner.status }}</td>

                                <td>
                                    <button
                                        v-if="examiner.status === 'Pending'"
                                        class="btn btn-success btn-sm me-2"
                                        @click="approveExaminer(examiner.examiner_id)">

                                        Approve

                                    </button>

                                    <button
                                        v-if="examiner.status === 'Approved'"
                                        class="btn btn-danger btn-sm"
                                        @click="deactivateExaminer(examiner.examiner_id)">

                                        Deactivate

                                    </button>
                                    <button
                                        v-if="examiner.status === 'Deactivated'"
                                        class="btn btn-success btn-sm"
                                        @click="approveExaminer(examiner.examiner_id)">
                                        Reactivate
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

import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'

import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

const router = useRouter()

const examiners = ref([])
const message = ref("")

const name = ref("")
const email = ref("")
const password = ref("")
const contact_details = ref("")
const department = ref("")

const search = ref("")

const filteredExaminers = computed(() => {

    const query = search.value.trim().toLowerCase()

    return examiners.value.filter(examiner =>
        examiner.name.toLowerCase().includes(query) ||
        String(examiner.examiner_id).includes(query)
    )
})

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


async function addExaminer() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/admin/examiners",
        {
            method: "POST",

            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                name: name.value,
                email: email.value,
                password: password.value,
                contact_details: contact_details.value,
                department: department.value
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

        name.value = ""
        email.value = ""
        password.value = ""
        contact_details.value = ""
        department.value = ""

        await fetchExaminers()
    }
}


async function approveExaminer(examiner_id) {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examiners/${examiner_id}/approve`,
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
        await fetchExaminers()
    }
}


async function deactivateExaminer(examiner_id) {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examiners/${examiner_id}/deactivate`,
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
        await fetchExaminers()
    }
}


onMounted(fetchExaminers)

</script>