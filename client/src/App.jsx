import { Suspense, lazy } from "react"
import { BrowserRouter as Router, Routes, Route, Link } from "react-router-dom"
import ProtectedRoute from "./routes/ProtectedRoute"

// Route-level code splitting for faster initial load
const LandingPage = lazy(() => import("./pages/Landingpage"))
const Login = lazy(() => import("./pages/Login"))
const Register = lazy(() => import("./pages/Register"))
const Dashboard = lazy(() => import("./pages/Dashboard"))
const ChatPage = lazy(() => import("./pages/Chatpage"))
const CasesPage = lazy(() => import("./pages/Casespage"))
const CaseDetailPage = lazy(() => import("./pages/Casedetailpage"))
const AppointmentsPage = lazy(() => import("./pages/Appointmentspage"))
const BillingPage = lazy(() => import("./pages/Billingpage"))
const NotificationsPage = lazy(() => import("./pages/NotificationsPage"))
const LawyersPage = lazy(() => import("./pages/LawyersPage"))
const LawyerDetailPage = lazy(() => import("./pages/LawyerDetailPage"))
const LawyerProfileEditPage = lazy(() => import("./pages/LawyerProfileEditPage"))
const HearingsPage = lazy(() => import("./pages/HearingsPage"))
const ClientsPage = lazy(() => import("./pages/ClientsPage"))

function PageLoader() {
  return (
    <div className="vh-100 d-flex flex-column justify-content-center align-items-center bg-light">
      <div className="spinner-border text-primary mb-2" role="status" />
      <small className="text-muted fw-semibold">Loading LawCore workspace...</small>
    </div>
  )
}

function App() {
  return (
    <Router>
      <Suspense fallback={<PageLoader />}>
        <Routes>
          {/* ── Public ────────────────────────────────────── */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/lawyers" element={<LawyersPage />} />
          <Route path="/lawyers/:userId" element={<LawyerDetailPage />} />

          {/* ── Protected ─────────────────────────────────── */}
          <Route path="/dashboard" element={
            <ProtectedRoute><Dashboard /></ProtectedRoute>
          } />
          <Route path="/cases" element={
            <ProtectedRoute><CasesPage /></ProtectedRoute>
          } />
          <Route path="/cases/:id" element={
            <ProtectedRoute><CaseDetailPage /></ProtectedRoute>
          } />
          <Route path="/appointments" element={
            <ProtectedRoute><AppointmentsPage /></ProtectedRoute>
          } />
          <Route path="/billing" element={
            <ProtectedRoute><BillingPage /></ProtectedRoute>
          } />
          <Route path="/notifications" element={
            <ProtectedRoute><NotificationsPage /></ProtectedRoute>
          } />
          <Route path="/chat/:caseId" element={
            <ProtectedRoute><ChatPage /></ProtectedRoute>
          } />
          <Route path="/hearings" element={
            <ProtectedRoute><HearingsPage /></ProtectedRoute>
          } />

          {/* ── Lawyer only ───────────────────────────────── */}
          <Route path="/profile/edit" element={
            <ProtectedRoute allowedRoles={["LAWYER"]}>
              <LawyerProfileEditPage />
            </ProtectedRoute>
          } />

          {/* ── Admin only ────────────────────────────────── */}
          <Route path="/clients" element={
            <ProtectedRoute allowedRoles={["ADMIN"]}>
              <ClientsPage />
            </ProtectedRoute>
          } />

          {/* ── 404 ───────────────────────────────────────── */}
          <Route path="*" element={
            <div className="vh-100 d-flex flex-column justify-content-center align-items-center">
              <h1 className="fw-bold">404</h1>
              <p className="text-muted">Page not found</p>
              <Link to="/" className="btn btn-primary">Back to Home</Link>
            </div>
          } />
        </Routes>
      </Suspense>
    </Router>
  )
}

export default App
