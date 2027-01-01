import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import AdminDashboard from '../views/AdminDashboard.vue'
import ExaminerDashboard from '../views/ExaminerDashboard.vue'
import StudentDashboard from '../views/StudentDashboard.vue'
import StudentRegister from '../views/StudentRegister.vue'
import CourseManagement from '../views/CourseManagement.vue'
import ExaminationManagement from '../views/ExaminationManagement.vue'
import RubricManagement from '../views/RubricManagement.vue'
import ExaminerManagement from '../views/ExaminerManagement.vue'
import StudentManagement from '../views/StudentManagement.vue'
import SlotManagement from '../views/SlotManagement.vue'
import BookingManagement from '../views/BookingManagement.vue'
import ExaminerExaminations from '../views/ExaminerExaminations.vue'
import ExaminerSlots from '../views/ExaminerSlots.vue'
import ExaminerBookings from '../views/ExaminerBookings.vue'
import ExaminerEvaluations from '../views/ExaminerEvaluations.vue'
import StudentProfile from '../views/StudentProfile.vue'
import StudentExaminations from '../views/StudentExaminations.vue'
import StudentBookings from '../views/StudentBookings.vue'
import StudentResults from '../views/StudentResults.vue'
import Home from '../views/Home.vue'

const routes = [
    
    {
        path: '/',
        component: Home
    },
    {
        path: '/login',
        component: Login
    },
    {
        path: '/admin/dashboard',
        component: AdminDashboard
    },
    {
        path: '/examiner/dashboard',
        component: ExaminerDashboard
    },
    {
        path: '/student/dashboard',
        component: StudentDashboard
    },
    {
        path: '/student/register',
        component: StudentRegister
    },
    {
        path: '/admin/courses',
        component: CourseManagement
    },
    {
        path: '/admin/examinations',
        component: ExaminationManagement
    },
    {
        path: '/admin/examinations/:exam_id/rubrics',
        component: RubricManagement
    },
    {
        path: '/admin/examiners',
        component: ExaminerManagement
    },
    {
        path: '/admin/students',
        component: StudentManagement
    },
    {
        path: '/admin/slots',
        component: SlotManagement
    },
    {
        path: '/admin/bookings',
        component: BookingManagement
    },
    {
        path: '/examiner/examinations',
        component: ExaminerExaminations
    },
    {
        path: '/examiner/slots',
        component: ExaminerSlots
    },
    {
        path: '/examiner/bookings',
        component: ExaminerBookings
    },
    {
        path: '/examiner/evaluations',
        component: ExaminerEvaluations
    },
    {
        path: '/student/profile',
        component: StudentProfile
    },
    {
        path: '/student/examinations',
        component: StudentExaminations
    },
    {
        path: '/student/bookings',
        component: StudentBookings
    },
    {
        path: '/student/results',
        component: StudentResults
    },
]



const router = createRouter({
    history: createWebHistory(),
    routes: routes
})

router.beforeEach((to, from) => {
    const token = localStorage.getItem("token")
    const role = localStorage.getItem("role")

    if (to.path.startsWith("/admin/")) {
        if (!token || role !== "Admin") {
            return "/login"
        }
    }

    if (to.path.startsWith("/examiner/"))  {
        if (!token || role !== "Examiner") {
            return "/login"
        }
    }

    if (to.path.startsWith("/student/") && to.path !== "/student/register") {
        if (!token || role !== "Student") {
            return "/login"
        }
    }

    return true
})

export default router

