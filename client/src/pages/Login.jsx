import { useState, useContext, useEffect } from "react"
import { AuthContext } from "../context/authContextInstance"
import { useNavigate, useLocation, Link } from "react-router-dom"
import { toast, ToastContainer } from "react-toastify"

const getSafeRedirect = (raw) => {
  if (!raw || !raw.startsWith("/") || raw.startsWith("//")) return "/dashboard"
  return raw
}

function Login() {
  const { user, loginUser } = useContext(AuthContext)
  const navigate = useNavigate()
  const location = useLocation()

  const prefillState = location.state || {}
  const [username, setUsername] = useState(() => prefillState.prefillUsername || "")
  const [password, setPassword] = useState(() => prefillState.prefillPassword || "")
  const [justRegistered] = useState(() => Boolean(prefillState.justRegistered))
  const [registeredRole] = useState(() => prefillState.registeredRole || null)
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)

  const params = new URLSearchParams(location.search)
  const redirectTo = getSafeRedirect(params.get("redirect"))
  const sessionExpired = params.get("session") === "expired"

  // Clear one-time registration credentials from browser history state immediately
  useEffect(() => {
    if (location.state?.prefillUsername || location.state?.prefillPassword) {
      window.history.replaceState({}, document.title, location.pathname + location.search)
    }
  }, [location.pathname, location.search, location.state])

  // Redirect already authenticated users straight to their destination
  useEffect(() => {
    if (user && localStorage.getItem("access_token")) {
      navigate(redirectTo, { replace: true })
    }
  }, [user, navigate, redirectTo])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!username.trim() || !password.trim()) {
      toast.error("Please enter username and password.")
      return
    }
    setLoading(true)
    const { success, error } = await loginUser(username.trim(), password)
    setLoading(false)

    if (success) {
      navigate(redirectTo, { replace: true })
    } else {
      toast.error(error || "Invalid username or password.")
    }
  }

  return (
    <div className="auth-container">
      <ToastContainer position="top-right" autoClose={3000} />

      <div className="auth-box">
        <div className="text-center mb-4">
          <div
            className="d-inline-flex align-items-center justify-content-center rounded-circle mb-2"
            style={{ width: 56, height: 56, background: "rgba(24, 95, 165, 0.1)", fontSize: 28 }}
          >
            ⚖️
          </div>
          <h3 className="fw-bold mb-1 text-dark" style={{ letterSpacing: "-0.02em" }}>
            Sign In to LawCore
          </h3>
          <p className="text-muted small mb-0">
            Access your legal matters, consultations &amp; verified advocate tools
          </p>
        </div>

        {justRegistered && (
          <div
            className="alert alert-success py-2 px-3 small mb-3"
            role="status"
            style={{ borderRadius: "10px" }}
          >
            <strong>Registration complete!</strong>{" "}
            {registeredRole === "LAWYER"
              ? "Your advocate credentials are autofilled—sign in to apply for the Lawyers Directory."
              : "Your client credentials are autofilled—click Sign In to continue."}
          </div>
        )}

        {sessionExpired && !justRegistered && (
          <div className="alert alert-warning py-2 px-3 small mb-3" role="alert" style={{ borderRadius: "10px" }}>
            Your session expired. Please sign in again to continue.
          </div>
        )}

        <form onSubmit={handleSubmit} autoComplete="on">
          <div className="mb-3">
            <label htmlFor="login-username" className="form-label small fw-semibold text-secondary mb-1">
              Username
            </label>
            <input
              id="login-username"
              name="username"
              type="text"
              autoComplete="username"
              className="form-control"
              placeholder="Enter your username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              autoFocus={!justRegistered}
            />
          </div>

          <div className="mb-4">
            <div className="d-flex justify-content-between align-items-center mb-1">
              <label htmlFor="login-password" className="form-label small fw-semibold text-secondary mb-0">
                Password
              </label>
            </div>
            <div className="input-group">
              <input
                id="login-password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                className="form-control"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button
                type="button"
                className="btn btn-outline-secondary"
                onClick={() => setShowPassword(prev => !prev)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary w-100 py-2 fw-bold d-flex align-items-center justify-content-center gap-2"
            disabled={loading}
            style={{ borderRadius: "10px", background: "var(--color-primary)", borderColor: "var(--color-primary)" }}
          >
            {loading ? (
              <>
                <span className="spinner-border spinner-border-sm" />
                <span>Signing in...</span>
              </>
            ) : (
              <span>Sign In to Dashboard</span>
            )}
          </button>

          <p className="text-center mt-3 mb-0 text-muted small">
            Don't have an account?{" "}
            <Link to="/register" className="text-primary fw-bold text-decoration-none">
              Register now
            </Link>
          </p>

          <div className="text-center mt-2">
            <Link to="/" className="text-secondary small text-decoration-none">
              ← Return to LawCore Home
            </Link>
          </div>
        </form>
      </div>
    </div>
  )
}

export default Login
