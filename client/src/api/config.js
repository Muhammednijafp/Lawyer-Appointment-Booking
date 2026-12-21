export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/"

export const MEDIA_BASE_URL =
  import.meta.env.VITE_MEDIA_BASE_URL || "http://127.0.0.1:8000"

export const WS_BASE_URL =
  import.meta.env.VITE_WS_BASE_URL || "ws://127.0.0.1:8000"

export const RAZORPAY_KEY_ID =
  import.meta.env.VITE_RAZORPAY_KEY_ID || ""

export const getMediaUrl = (path) => {
  if (!path) return ""
  if (path.startsWith("http://") || path.startsWith("https://")) return path
  const base = MEDIA_BASE_URL.replace(/\/+$/, "")
  const normalized = path.startsWith("/") ? path : `/${path}`
  return `${base}${normalized}`
}

