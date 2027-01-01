<template>
    <div class="min-vh-100 bg-light d-flex align-items-center justify-content-center p-3">

        <div class="card shadow-sm border-0 rounded-4 p-4 w-100"
            style="max-width: 450px;">

            <h3 class="text-center fw-bold mb-3">
                Examination Management Portal V2
            </h3>

            <hr>

            <h4 class="text-center mt-3">
                Student Registration
            </h4>

            <p class="text-center text-muted mb-4">
                Create your student account
            </p>

            <form @submit.prevent="register">

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <div class="mb-3">
                    <label for="register-name" class="form-label">Full name</label>

                    <input
                        id="register-name"
                        type="text"
                        v-model="name"
                        class="form-control"
                        placeholder="Enter your name"
                        required>
                </div>

                <div class="mb-3">
                    <label for="register-email" class="form-label">Email address</label>

                    <input
                        id="register-email"
                        type="email"
                        v-model="email"
                        class="form-control"
                        placeholder="Enter your email"
                        required>
                </div>

                <div class="mb-4">
                    <label for="register-password" class="form-label">Password</label>

                    <input
                        id="register-password"
                        type="password"
                        v-model="password"
                        class="form-control"
                        placeholder="Create a password"
                        required>
                </div>

                <button type="submit" class="btn btn-primary w-100">
                    Register
                </button>

            </form>

            <div class="text-center mt-4">
                <RouterLink to="/login"
                    class="text-decoration-none">
                    Already registered? Login
                </RouterLink>
            </div>

        </div>
    </div>
</template>



<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const name = ref('')
const email = ref('')
const password = ref('')
const error = ref('')

const router = useRouter()

async function register() {
    error.value = ''

    const response = await fetch("http://127.0.0.1:5000/api/student/register", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            name: name.value,
            email: email.value,
            password: password.value
        })
    })

    const data = await response.json()

    if (response.ok) {
        router.push('/login')
    } else {
        error.value = data.message
    }
}
</script>