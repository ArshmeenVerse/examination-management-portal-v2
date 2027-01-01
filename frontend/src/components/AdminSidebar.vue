<template>
    <aside class="bg-light border-end p-3">

        <h5 class="mb-4">Admin Panel</h5>

        <div class="nav nav-pills flex-column gap-2">

            <router-link to="/admin/dashboard"
                class="nav-link" active-class="active">
                Dashboard
            </router-link>

            <router-link to="/admin/courses"
                class="nav-link" active-class="active">
                Courses
            </router-link>

            <RouterLink to="/admin/examinations"
                class="nav-link" active-class="active">
                Examinations
            </RouterLink>

            <RouterLink to="/admin/examiners"
                class="nav-link" active-class="active">
                Examiners
            </RouterLink>

            <RouterLink to="/admin/students"
                class="nav-link"
                active-class="active">
                Students
            </RouterLink>

            <RouterLink to="/admin/slots"
                class="nav-link"
                active-class="active">
                Slots
            </RouterLink>

            <RouterLink to="/admin/bookings"
                class="nav-link"
                active-class="active">
                Bookings
            </RouterLink>

        </div>

    </aside>
</template>