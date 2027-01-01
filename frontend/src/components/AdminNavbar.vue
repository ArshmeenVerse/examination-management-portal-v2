<template>
    <nav class="navbar navbar-dark bg-dark px-3">
        <span class="navbar-brand">
            Examination Management Portal
        </span>

        <button class="btn btn-outline-light" @click="logout">
            Logout
        </button>
    </nav>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

function logout() {
    localStorage.removeItem("token")
    localStorage.removeItem("role")
    router.push('/login')
}
</script>