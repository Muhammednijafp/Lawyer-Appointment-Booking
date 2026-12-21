import { useContext } from "react"
import { Navigate, useLocation } from "react-router-dom"
import { AuthContext } from "../context/authContextInstance"

function ProtectedRoute({ children, allowedRoles }) {
  const { user } = useContext(AuthContext)
  const location = useLocation()
  const hasToken = Boolean(localStorage.getItem("access_token"))

  if (!user || !hasToken) {
    return (
      <Navigate
        to={`/login?redirect=${encodeURIComponent(location.pathname + location.search)}`}
        replace
      />
    )
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />
  }

  return children
}

export default ProtectedRoute
