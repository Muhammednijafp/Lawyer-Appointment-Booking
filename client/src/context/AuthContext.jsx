import { useEffect, useState } from "react"
import { loginUser as loginUserApi, getCurrentUser } from "../api/fetchApi"
import { AuthContext } from "./authContextInstance"

const getInitialUser = () => {
  const token = localStorage.getItem("access_token")
  const rawUser = localStorage.getItem("user")
  if (!token || !rawUser) return null
  try {
    return JSON.parse(rawUser)
  } catch {
    localStorage.removeItem("user")
    return null
  }
}

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(getInitialUser)

  // Sync user profile on initial mount when a token is already stored
  useEffect(() => {
    const token = localStorage.getItem("access_token")
    if (!token) return
    getCurrentUser()
      .then((res) => {
        localStorage.setItem("user", JSON.stringify(res.data))
        setUser(res.data)
      })
      .catch(() => {
        // Handled by commonApi interceptor if refresh also fails
      })
  }, [])

  const loginUser = async (username, password) => {
    try {
      const tokenRes = await loginUserApi({ username, password })
      localStorage.setItem("access_token", tokenRes.data.access)
      localStorage.setItem("refresh_token", tokenRes.data.refresh)

      const userRes = await getCurrentUser()
      const userData = userRes.data
      localStorage.setItem("user", JSON.stringify(userData))
      setUser(userData)

      return { success: true, user: userData, error: null }
    } catch (error) {
      const message =
        error.response?.data?.detail ||
        error.response?.data?.error ||
        "Invalid username or password."
      return { success: false, user: null, error: message }
    }
  }

  const logoutUser = () => {
    localStorage.removeItem("access_token")
    localStorage.removeItem("refresh_token")
    localStorage.removeItem("user")
    setUser(null)
  }

  const updateUser = (updatedData) => {
    const merged = { ...user, ...updatedData }
    localStorage.setItem("user", JSON.stringify(merged))
    setUser(merged)
  }

  return (
    <AuthContext.Provider value={{ user, loginUser, logoutUser, updateUser }}>
      {children}
    </AuthContext.Provider>
  )
}
