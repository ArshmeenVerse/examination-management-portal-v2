
<template>
    <div class="d-flex flex-column min-vh-100">

        <StudentNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <StudentSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Student Dashboard</h1>

                <div v-if="errorMessage" class="alert alert-danger">
                    {{ errorMessage }}
                </div>

                <div v-if="successMessage" class="alert alert-success">
                    {{ successMessage }}
                </div>

                <div class="row g-3">

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Available Examinations</h5>
                                <h2>{{ stats.total_available_examinations }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Available Slots</h5>
                                <h2>{{ stats.total_available_slots }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Upcoming Examinations</h5>
                                <h2>{{ stats.total_upcoming_examinations }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Booked Slots</h5>
                                <h2>{{ stats.total_booked_slots }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Published Results</h5>
                                <h2>{{ stats.total_published_results ?? '—' }}</h2>
                            </div>
                        </div>
                    </div>

                </div>

                <div class="card mt-4">
                    <div class="card-body">

                        <h5>Examination History</h5>

                        <p>Export your examination history as a CSV file.</p>

                        <button
                            class="btn btn-primary"
                            @click="exportHistory"
                            :disabled="exporting"
                        >
                            {{ exporting ? 'Generating CSV...' : 'Export Examination History' }}
                        </button>

                    </div>
                </div>

            </div>
        </div>
    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import StudentNavbar from '../components/StudentNavbar.vue'
import StudentSidebar from '../components/StudentSidebar.vue'

const stats = ref({
    total_available_examinations: 0,
    total_available_slots: 0,
    total_upcoming_examinations: 0,
    total_booked_slots: 0,
    total_published_results: null
})

const errorMessage = ref('')
const successMessage = ref('')
const exporting = ref(false)

async function fetchStats() {
    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            "http://127.0.0.1:5000/api/student/dashboard", {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        if (response.ok) {
            stats.value = await response.json()
        } else {
            errorMessage.value = "Failed to fetch dashboard statistics"
        }

    } catch (error) {
        errorMessage.value = "Unable to connect to the server"
    }
}

async function exportHistory() {

    exporting.value = true
    errorMessage.value = ''
    successMessage.value = ''

    const token = localStorage.getItem("token")

    try {

        const response = await fetch(
            "http://127.0.0.1:5000/api/student/export", {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (!response.ok) {
            throw new Error(data.message || "Unable to start export")
        }

        const taskId = data.task_id

        for (let attempt = 0; attempt < 60; attempt++) {

            await new Promise(resolve => setTimeout(resolve, 1000))

            const statusResponse = await fetch(
                `http://127.0.0.1:5000/api/student/export/${taskId}`, {
                    method: "GET",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            )

            const task = await statusResponse.json()

            if (!statusResponse.ok) {
                throw new Error(task.message || "Unable to check export status")
            }

            if (task.status === "SUCCESS") {

                const blob = new Blob(
                    [task.csv_data],
                    { type: "text/csv;charset=utf-8" }
                )

                const url = URL.createObjectURL(blob)

                const link = document.createElement("a")

                link.href = url
                link.download = "examination_history.csv"

                document.body.appendChild(link)
                link.click()
                link.remove()

                URL.revokeObjectURL(url)

                successMessage.value = "CSV export completed successfully."

                return
            }

            if (task.status === "FAILURE") {
                throw new Error("CSV export failed")
            }
        }

        throw new Error("Export is taking longer than expected.")

    } catch (error) {

        errorMessage.value = error.message

    } finally {

        exporting.value = false
    }
}

onMounted(fetchStats)
</script>
