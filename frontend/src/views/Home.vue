
<template>
    <div class="min-vh-100 d-flex flex-column">

        <!-- Navigation Bar -->

        <nav class="navbar bg-white border-bottom py-3">
            <div class="container gap-3">

                <RouterLink to="/"
                    class="navbar-brand d-flex align-items-center gap-2 me-0">

                    <span class="brand-icon bg-primary text-white rounded-3 d-flex align-items-center justify-content-center">

                        <svg width="28" height="28" viewBox="0 0 24 24"
                            fill="none" stroke="currentColor"
                            stroke-width="1.8" stroke-linecap="round"
                            stroke-linejoin="round" aria-hidden="true">

                            <path d="m2 9 10-5 10 5-10 5-10-5Z M6 11v5c3 3 9 3 12 0v-5 M22 9v7" />

                        </svg>

                    </span>

                    <span>
                        <span class="d-block fw-bold text-primary lh-sm">
                            EMP V2
                        </span>

                        <small class="d-none d-sm-block text-secondary brand-subtitle">
                            Examination Management Portal
                        </small>
                    </span>

                </RouterLink>

                <div class="d-flex align-items-center gap-2">

                    <RouterLink to="/"
                        class="nav-link text-primary fw-semibold me-3 d-none d-md-block">
                        Home
                    </RouterLink>

                    <RouterLink to="/login"
                        class="btn btn-outline-primary px-3">
                        Login
                    </RouterLink>

                    <RouterLink to="/student/register"
                        class="btn btn-primary px-3">
                        Register
                    </RouterLink>

                </div>

            </div>
        </nav>


        <!-- Hero Section -->

        <section class="hero-section py-5">

            <div class="container py-lg-4">

                <div class="row align-items-center g-4">

                    <div class="col-lg-6">

                        <span class="badge rounded-pill bg-primary-subtle text-primary px-3 py-2 mb-3 text-wrap">
                            Examination Management Portal V2
                        </span>

                        <h1 class="display-4 fw-bold mb-3 hero-heading">

                            Examinations,<br>

                            <span class="text-primary">
                                made simpler.
                            </span>

                        </h1>

                        <p class="lead text-secondary mb-4">
                            Manage examinations, schedule slots and access
                            results through one centralized platform.
                        </p>

                        <div class="d-flex flex-wrap gap-3">

                            <RouterLink to="/login"
                                class="btn btn-primary btn-lg px-4">
                                Get Started &rarr;
                            </RouterLink>

                            <RouterLink to="/student/register"
                                class="btn btn-outline-primary btn-lg px-4">
                                Student Registration
                            </RouterLink>

                        </div>

                    </div>


                    <!-- Academic Illustration -->

                    <div class="col-lg-6 text-center">

                        <img
                            :src="heroImage"
                            class="img-fluid hero-image rounded-4"
                            alt="Illustration of a laptop with an examination checklist, books and a calendar"
                            width="765"
                            height="432">

                    </div>

                </div>

            </div>

        </section>


        <!-- User Roles Section -->

        <section class="py-5 flex-grow-1">

            <div class="container">

                <div class="text-center mb-4">

                    <h2 class="fw-bold hero-heading">
                        One platform. Three roles.
                    </h2>

                    <p class="text-secondary mb-0">
                        Designed for every part of the examination process.
                    </p>

                </div>

                <div class="row g-4">


                    <!-- Administrator Card -->

                    <div class="col-md-4">

                        <div class="card role-card admin-card rounded-4 h-100">

                            <div class="card-body p-4 d-flex align-items-start gap-3">

                                <div class="role-icon bg-primary-subtle text-primary rounded-3">

                                    <svg width="32" height="32"
                                        viewBox="0 0 24 24"
                                        fill="none" stroke="currentColor"
                                        stroke-width="1.7"
                                        stroke-linecap="round"
                                        stroke-linejoin="round"
                                        aria-hidden="true">

                                        <path d="M12 3c3 2 6 3 8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6c2 0 5-1 8-3Z" />

                                    </svg>

                                </div>

                                <div>

                                    <h5 class="fw-bold hero-heading mb-2">
                                        Administrator
                                    </h5>

                                    <p class="text-secondary mb-0">
                                        Manage examinations, courses and result publication.
                                    </p>

                                </div>

                            </div>

                        </div>

                    </div>


                    <!-- Examiner Card -->

                    <div class="col-md-4">

                        <div class="card role-card examiner-card rounded-4 h-100">

                            <div class="card-body p-4 d-flex align-items-start gap-3">

                                <div class="role-icon bg-success-subtle text-success rounded-3">

                                    <svg width="32" height="32"
                                        viewBox="0 0 24 24"
                                        fill="none" stroke="currentColor"
                                        stroke-width="1.7"
                                        stroke-linecap="round"
                                        stroke-linejoin="round"
                                        aria-hidden="true">

                                        <path d="M9 5H6a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3 M9 14l2 2 5-5" />

                                        <rect x="9" y="2" width="6"
                                            height="5" rx="1.5" />

                                    </svg>

                                </div>

                                <div>

                                    <h5 class="fw-bold hero-heading mb-2">
                                        Examiner
                                    </h5>

                                    <p class="text-secondary mb-0">
                                        Create slots, assess students and submit marks.
                                    </p>

                                </div>

                            </div>

                        </div>

                    </div>


                    <!-- Student Card -->

                    <div class="col-md-4">

                        <div class="card role-card student-card rounded-4 h-100">

                            <div class="card-body p-4 d-flex align-items-start gap-3">

                                <div class="role-icon student-icon rounded-3">

                                    <svg width="32" height="32"
                                        viewBox="0 0 24 24"
                                        fill="none" stroke="currentColor"
                                        stroke-width="1.7"
                                        stroke-linecap="round"
                                        stroke-linejoin="round"
                                        aria-hidden="true">

                                        <path d="m2 9 10-5 10 5-10 5-10-5Z M6 11v5c3 3 9 3 12 0v-5 M22 9v7" />

                                    </svg>

                                </div>

                                <div>

                                    <h5 class="fw-bold hero-heading mb-2">
                                        Student
                                    </h5>

                                    <p class="text-secondary mb-0">
                                        Book slots, track examination history and access results.
                                    </p>

                                </div>

                            </div>

                        </div>

                    </div>

                </div>

            </div>

        </section>


        <!-- Footer -->

        <footer class="bg-light border-top py-4">

            <div class="container text-center small text-secondary">

                <span class="fw-semibold text-dark">
                    Examination Management Portal V2
                </span>

                <span class="mx-2 d-none d-md-inline">|</span>

                <span class="d-block d-md-inline">
                    Modern Application Development II | IIT Madras
                </span>

            </div>

        </footer>

    </div>
</template>


<script setup>
import heroImage from '../assets/exam-hero.webp'
</script>


<style scoped>
.brand-icon {
    width: 44px;
    height: 44px;
    flex-shrink: 0;
}

.brand-subtitle {
    font-size: 12px;
}

.hero-section {
    background: linear-gradient(120deg, #eaf2ff, #f5f9ff);
}

.hero-heading {
    color: #172b4d;
}

.hero-image {
    width: 100%;
    height: auto;
    mix-blend-mode: multiply;
}

.role-icon {
    width: 58px;
    height: 58px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
}

.student-icon {
    background-color: #f1eafe;
    color: #7950dc;
}

.role-card {
    border: 1px solid #dbe4f0;
    overflow: hidden;
    transition: box-shadow 0.2s, transform 0.2s;
}

.admin-card {
    background: linear-gradient(145deg, white 84%, #e7f1ff 84%);
}

.examiner-card {
    background: linear-gradient(145deg, white 84%, #e3f5eb 84%);
}

.student-card {
    background: linear-gradient(145deg, white 84%, #f1eafe 84%);
}

.role-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.07);
}
</style>
