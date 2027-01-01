<template>
    <div class="d-flex flex-column min-vh-100">

        <StudentNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <StudentSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Published Results</h1>

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <p v-if="loading">Loading results...</p>

                <p v-else-if="results.length === 0">
                    No published results found.
                </p>

                <div v-else class="table-responsive">

                    <table class="table table-bordered table-hover">

                        <thead class="table-dark">
                            <tr>
                                <th>Course</th>
                                <th>Examination</th>
                                <th>Examination Date</th>
                                <th>Marks Obtained</th>
                                <th>Maximum Marks</th>
                                <th>Examiner Remarks</th>
                            </tr>
                        </thead>

                        <tbody>

                            <tr v-for="result in results"
                                :key="result.evaluation_id">

                                <td>{{ result.course_name }}</td>

                                <td>{{ result.exam_name }}</td>

                                <td>{{ result.exam_date }}</td>

                                <td>{{ result.total_marks }}</td>

                                <td>{{ result.max_marks }}</td>

                                <td>{{ result.remarks || '—' }}</td>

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
import StudentNavbar from '../components/StudentNavbar.vue'
import StudentSidebar from '../components/StudentSidebar.vue'

const results = ref([])
const error = ref('')
const loading = ref(true)

async function fetchResults() {

    const token = localStorage.getItem("token")

    const response = await fetch(
        "http://127.0.0.1:5000/api/student/results",
        {
            headers: {
                "Authorization": `Bearer ${token}`
            }
        }
    )

    const data = await response.json()

    if (response.ok) {
        results.value = data
    } else {
        error.value = data.message || "Unable to fetch results"
    }

    loading.value = false
}

onMounted(fetchResults)
</script>