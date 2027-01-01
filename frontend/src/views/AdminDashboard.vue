<template>
    <div class="d-flex flex-column min-vh-100">

        <AdminNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <AdminSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">Admin Dashboard</h1>

                <div class="row">

                    <div class="col-md-6 col-xl-4 mb-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5>Total Courses</h5>
                                <h2>{{ stats.total_courses }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-4 mb-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5>Total Examinations</h5>
                                <h2>{{ stats.total_examinations }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-4 mb-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5>Total Examiners</h5>
                                <h2>{{ stats.total_examiners }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-4 mb-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5>Total Students</h5>
                                <h2>{{ stats.total_students }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-4 mb-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5>Total Slots</h5>
                                <h2>{{ stats.total_slots }}</h2>
                            </div>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-4 mb-3">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5>Total Bookings</h5>
                                <h2>{{ stats.total_bookings }}</h2>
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
import { useRouter } from 'vue-router'

import AdminNavbar from '../components/AdminNavbar.vue'
import AdminSidebar from '../components/AdminSidebar.vue'

const router = useRouter()

const stats = ref({
    total_courses: 0,
    total_examinations: 0,
    total_examiners: 0,
    total_students: 0,
    total_slots: 0,
    total_bookings: 0
})

function logout() {
    localStorage.removeItem("token")
    localStorage.removeItem("role")
    router.push('/login')
}

onMounted(async () => {
    const token = localStorage.getItem("token")

    const response = await fetch("http://127.0.0.1:5000/api/admin/dashboard", {
        method: "GET",
        headers: {
            "Authorization": `Bearer ${token}`
        }
    })

    if (!response.ok) {
        logout()
    }
    else{
        stats.value = await response.json()
    }
})
</script>