<template>
    <div class="bg-light border-end p-3">
        <h5 class="mb-3">Menu</h5>

        <div class="nav nav-pills flex-column gap-2">

            <router-link
                to="/student/dashboard"
                class="nav-link"
                active-class="active">
                Dashboard
            </router-link>

            <router-link
                to="/student/examinations"
                class="nav-link"
                active-class="active">
                Examinations
            </router-link>

            <router-link
                to="/student/bookings"
                class="nav-link"
                active-class="active">
                My Bookings
            </router-link>

            <router-link
                to="/student/results"
                class="nav-link"
                active-class="active">
                Results
            </router-link>

            <router-link
                to="/student/profile"
                class="nav-link"
                active-class="active">
                My Profile
            </router-link>

        </div>
    </div>
</template>