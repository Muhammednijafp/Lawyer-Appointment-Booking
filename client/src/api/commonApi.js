import axios from "axios"
import { API_BASE_URL } from "./config"

let refreshPromise = null

const clearAuthAndRedirectToLogin = () => {
  localStorage.removeItem("access_token")
  localStorage.removeItem("refresh_token")
  localStorage.removeItem("user")
  if (!window.location.pathname.startsWith("/login")) {
    const redirect = encodeURIComponent(window.location.pathname + window.location.search)
    window.location.replace(`/login?session=expired&redirect=${redirect}`)
  }
}

const refreshAccessToken = async () => {
  if (!refreshPromise) {
    const refreshToken = localStorage.getItem("refresh_token")
    if (!refreshToken) {
      return Promise.reject(new Error("Missing refresh token"))
    }
    refreshPromise = axios
      .post(`${API_BASE_URL}token/refresh/`, { refresh: refreshToken })
      .then((res) => {
        const newAccess = res.data.access
        localStorage.setItem("access_token", newAccess)
        return newAccess
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

const commonApi = async (reqUrl, reqMethod, reqData = null, customConfig = {}) => {
  const token = localStorage.getItem("access_token")
  const { responseType, skipAuthRedirect, ...customHeaders } = customConfig

  const isFormData = reqData instanceof FormData

  const config = {
    url: `${API_BASE_URL}${reqUrl}`,
    method: reqMethod,
    data: reqData,
    headers: {
      ...(!isFormData && { "Content-Type": "application/json" }),
      ...(token && { Authorization: `Bearer ${token}` }),
      ...(!isFormData && customHeaders),
    },
    ...(responseType && { responseType }),
  }

  try {
    return await axios(config)
  } catch (error) {
    if (error.response?.status === 401 && !skipAuthRedirect && reqUrl !== "token/") {
      const refreshToken = localStorage.getItem("refresh_token")

      if (refreshToken) {
        try {
          const newAccess = await refreshAccessToken()
          config.headers.Authorization = `Bearer ${newAccess}`
          return await axios(config)
        } catch {
          clearAuthAndRedirectToLogin()
        }
      } else if (token) {
        clearAuthAndRedirectToLogin()
      }
    }

    throw error
  }
}

export default commonApi
