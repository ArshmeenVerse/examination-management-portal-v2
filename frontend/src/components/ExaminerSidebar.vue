<template>
    <div class="bg-light border-end p-3">
        <h5 class="mb-3">Menu</h5>

        <div class="nav nav-pills flex-column gap-2">

            <router-link
                to="/examiner/dashboard"
                class="nav-link"
                active-class="active">
                Dashboard
            </router-link>

            <router-link
                to="/examiner/examinations"
                class="nav-link"
                active-class="active">
                My Examinations
            </router-link>

            <router-link
                to="/examiner/slots"
                class="nav-link"
                active-class="active">
                Slot Management
            </router-link>

            <router-link
                to="/examiner/bookings"
                class="nav-link"
                active-class="active">
                Booked Students
            </router-link>

            <router-link
                to="/examiner/evaluations"
                class="nav-link"
                active-class="active">
                Evaluations
            </router-link>

        </div>
    </div>
</template>