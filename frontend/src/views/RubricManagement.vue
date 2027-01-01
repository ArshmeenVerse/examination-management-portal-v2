<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1>Rubric Management</h1>

                <p>Examination ID: {{ exam_id }}</p>

                <RouterLink
                    to="/admin/examinations"
                    class="btn btn-secondary mb-4">
                    Back to Examinations
                </RouterLink>

                <p v-if="message">{{ message }}</p>

                <h3>
                    {{ editingRubricId === null ? 'Add Rubric' : 'Edit Rubric' }}
                </h3>

                <form @submit.prevent="submitRubric" class="mb-4">

                    <div class="mb-3">
                        <label class="form-label">Criterion Name</label>
                        <input type="text"
                               v-model="criterion_name"
                               class="form-control" required>
                    </div>

                    <div class="row mb-3">

                        <div class="col-md-6">
                            <label class="form-label">Maximum Marks</label>
                            <input type="number"
                                   v-model.number="max_marks"
                                   class="form-control"
                                   min="1" required>
                        </div>

                        <div class="col-md-6">
                            <label class="form-label">Weightage (%)</label>
                            <input type="number"
                                   v-model.number="weightage"
                                   class="form-control"
                                   min="1" max="100" required>
                        </div>

                    </div>

                    <div class="mb-3">
                        <label class="form-label">Description</label>
                        <textarea v-model="description"
                                  class="form-control">
                        </textarea>
                    </div>

                    <button type="submit" class="btn btn-primary">
                        {{ editingRubricId === null ? 'Add Rubric' : 'Update Rubric' }}
                    </button>

                    <button
                        v-if="editingRubricId !== null"
                        type="button"
                        class="btn btn-secondary ms-2"
                        @click="cancelEdit">
                        Cancel
                    </button>

                </form>

                <hr>

                <h3>Examination Rubrics</h3>

                <div class="table-responsive">
                    <table class="table table-bordered table-striped">

                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Criterion Name</th>
                                <th>Maximum Marks</th>
                                <th>Weightage (%)</th>
                                <th>Description</th>
                                <th>Actions</th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr v-for="rubric in rubrics"
                                :key="rubric.rubric_id">

                                <td>{{ rubric.rubric_id }}</td>
                                <td>{{ rubric.criterion_name }}</td>
                                <td>{{ rubric.max_marks }}</td>
                                <td>{{ rubric.weightage }}%</td>
                                <td>{{ rubric.description }}</td>

                                <td>
                                    <button
                                        class="btn btn-warning btn-sm me-2"
                                        @click="editRubric(rubric)">
                                        Edit
                                    </button>

                                    <button
                                        class="btn btn-danger btn-sm"
                                        @click="deleteRubric(rubric.rubric_id)">
                                        Delete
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
import { useRoute, useRouter } from 'vue-router'

import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

const route = useRoute()
const router = useRouter()

const exam_id = route.params.exam_id

const rubrics = ref([])
const message = ref("")

const criterion_name = ref("")
const max_marks = ref("")
const weightage = ref("")
const description = ref("")

const editingRubricId = ref(null)


async function fetchRubrics() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/examinations/${exam_id}/rubrics`,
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
        message.value = "Unable to fetch rubrics"
    }
    else {
        rubrics.value = await response.json()
    }
}


function editRubric(rubric) {

    editingRubricId.value = rubric.rubric_id

    criterion_name.value = rubric.criterion_name
    max_marks.value = rubric.max_marks
    weightage.value = rubric.weightage
    description.value = rubric.description || ""

    message.value = ""
}


function cancelEdit() {

    editingRubricId.value = null

    criterion_name.value = ""
    max_marks.value = ""
    weightage.value = ""
    description.value = ""

    message.value = ""
}


async function submitRubric() {

    const token = localStorage.getItem("token")

    let url
    let method

    if (editingRubricId.value === null) {

        url = `http://127.0.0.1:5000/api/admin/examinations/${exam_id}/rubrics`
        method = "POST"

    }
    else {

        url = `http://127.0.0.1:5000/api/admin/rubrics/${editingRubricId.value}`
        method = "PUT"

    }

    const response = await fetch(url, {

        method: method,

        headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            criterion_name: criterion_name.value,
            max_marks: max_marks.value,
            weightage: weightage.value,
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
        cancelEdit()
        message.value = data.message
        await fetchRubrics()
    }
}


async function deleteRubric(rubric_id) {

    if (!confirm("Are you sure you want to delete this rubric?")) {
        return
    }

    const token = localStorage.getItem("token")

    const response = await fetch(
        `http://127.0.0.1:5000/api/admin/rubrics/${rubric_id}`,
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

        if (editingRubricId.value === rubric_id) {
            cancelEdit()
            message.value = data.message
        }

        await fetchRubrics()
    }
}


onMounted(fetchRubrics)

</script>