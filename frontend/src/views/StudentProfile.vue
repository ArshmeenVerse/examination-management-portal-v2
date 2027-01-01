<template>
    <div class="d-flex flex-column min-vh-100">

        <StudentNavbar />

        <div class="row g-0 flex-grow-1">

            <div class="col-md-3">
                <StudentSidebar class="h-100" />
            </div>

            <div class="col-md-9 p-4">

                <h1 class="mb-4">My Profile</h1>

                <div v-if="errorMessage" class="alert alert-danger">
                    {{ errorMessage }}
                </div>

                <div v-if="successMessage" class="alert alert-success">
                    {{ successMessage }}
                </div>

                <div class="card col-md-8">
                    <div class="card-body">

                        <form @submit.prevent="updateProfile">

                            <div class="mb-3">
                                <label class="form-label">Name</label>
                                <input type="text"
                                    class="form-control"
                                    v-model="name"
                                    maxlength="50"
                                    required>
                            </div>

                            <div class="mb-3">
                                <label class="form-label">Email</label>
                                <input type="email"
                                    class="form-control"
                                    v-model="email"
                                    maxlength="100"
                                    required>
                            </div>

                            <button type="submit"
                                class="btn btn-primary"
                                :disabled="!profileLoaded">
                                Update Profile
                            </button>

                        </form>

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

const name = ref('')
const email = ref('')
const errorMessage = ref('')
const successMessage = ref('')
const profileLoaded = ref(false)

const token = localStorage.getItem("token")

async function fetchProfile() {

    try {
        const response = await fetch(
            "http://127.0.0.1:5000/api/student/profile", {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        )

        const data = await response.json()

        if (response.ok) {
            name.value = data.name
            email.value = data.email
            profileLoaded.value = true
        } else {
            errorMessage.value = data.message
        }

    } catch (error) {
        errorMessage.value = "Unable to connect to the server"
    }
}

async function updateProfile() {

    errorMessage.value = ''
    successMessage.value = ''

    try {
        const response = await fetch(
            "http://127.0.0.1:5000/api/student/profile", {
                method: "PUT",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    name: name.value,
                    email: email.value
                })
            }
        )

        const data = await response.json()

        if (response.ok) {
            successMessage.value = data.message
        } else {
            errorMessage.value = data.message
        }

    } catch (error) {
        errorMessage.value = "Unable to connect to the server"
    }
}

onMounted(fetchProfile)
</script>