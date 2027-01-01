<template>
    <div class="d-flex flex-column min-vh-100">

        <ExaminerNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <ExaminerSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Examiner Dashboard</h1>

                <div class="row g-3">

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Assigned Examinations</h5>
                                <h2>{{ stats.total_examinations }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Total Slots</h5>
                                <h2>{{ stats.total_slots }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Booked Students</h5>
                                <h2>{{ stats.total_booked_students }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5>Pending Evaluations</h5>
                                <h2>{{ stats.pending_evaluations }}</h2>
                            </div>
                        </div>
                    </div>

                </div>

            </div>
        </div>
    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import ExaminerNavbar from '../components/ExaminerNavbar.vue'
import ExaminerSidebar from '../components/ExaminerSidebar.vue'

const stats = ref({
    total_examinations: 0,
    total_slots: 0,
    total_booked_students: 0,
    pending_evaluations: 0
})

async function fetchStats() {
    try {
        const token = localStorage.getItem("token")

        const response = await fetch(
            "http://127.0.0.1:5000/api/examiner/dashboard", {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        if (response.ok) {
            stats.value = await response.json()
        } else {
            console.error("Failed to fetch dashboard statistics")
        }

    } catch (error) {
        console.error(error)
    }
}

onMounted(fetchStats)
</script>