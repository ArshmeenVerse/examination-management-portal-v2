<template>
    <div class="min-vh-100 bg-light d-flex align-items-center justify-content-center p-3">

        <div class="card shadow-sm border-0 rounded-4 p-4 w-100"
            style="max-width: 450px;">

            <h3 class="text-center fw-bold mb-3">
                Examination Management Portal V2
            </h3>

            <hr>

            <h4 class="text-center mt-3">
                Welcome back
            </h4>

            <p class="text-center text-muted mb-4">
                Log in to access your dashboard
            </p>

            <form @submit.prevent="login">

                <div v-if="error" class="alert alert-danger">
                    {{ error }}
                </div>

                <div class="mb-3">
                    <label for="login-email" class="form-label">Email address</label>

                    <input
                        id="login-email"
                        type="email"
                        v-model="email"
                        class="form-control"
                        placeholder="Enter your email"
                        required>
                </div>

                <div class="mb-4">
                    <label for="login-password" class="form-label">Password</label>

                    <input
                        id="login-password"
                        type="password"
                        v-model="password"
                        class="form-control"
                        placeholder="Enter your password"
                        required>
                </div>

                <button type="submit" class="btn btn-primary w-100">
                    Login
                </button>

            </form>

            <div class="text-center mt-4">
                <RouterLink to="/student/register"
                    class="text-decoration-none">
                    New student? Register
                </RouterLink>
            </div>

        </div>
    </div>
</template>


<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const email = ref('')
const password = ref('')
const router = useRouter()
const error = ref('')

async function login() {
    error.value = ''

    const response = await fetch("http://127.0.0.1:5000/api/login", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            email: email.value,
            password: password.value
        })
    })

    const data = await response.json()

    if (response.ok) {
        localStorage.setItem("token", data.token)
        localStorage.setItem("role", data.role)
        console.log(data.role)

        if (data.role === "Admin") {
            router.push('/admin/dashboard')
        }
        else if (data.role === "Examiner") {
            router.push('/examiner/dashboard')
        }
        else if(data.role === "Student"){
            router.push('/student/dashboard')
        }
        else{
            console.log(data.message)
        }
            
    } else {
        error.value = data.message
    }
}

</script>