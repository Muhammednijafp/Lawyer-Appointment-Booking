import { useCallback, useEffect, useState } from "react"
import { Users } from "lucide-react"
import { toast, ToastContainer } from "react-toastify"
import DashboardLayout from "../layouts/DashboardLayout"
import { getAdminClients } from "../api/fetchApi"

function ClientsPage() {
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState("")

  const loadClients = useCallback(async () => {
    setLoading(true)
    try {
      const res = await getAdminClients()
      setClients(Array.isArray(res.data) ? res.data : res.data.results || [])
    } catch {
      toast.error("Failed to load registered clients.")
    }
    setLoading(false)
  }, [])

  useEffect(() => {
    const timer = setTimeout(() => {
      loadClients()
    }, 0)
    return () => clearTimeout(timer)
  }, [loadClients])

  const filtered = clients.filter(c =>
    !search.trim() ||
    c.username?.toLowerCase().includes(search.toLowerCase()) ||
    c.email?.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <DashboardLayout>
      <ToastContainer position="top-right" autoClose={3000} />

      <div className="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">
        <div>
          <h4 className="fw-bold mb-1 text-dark">Registered Clients</h4>
          <small className="text-muted">Overview of platform clients, contact details, and case activity.</small>
        </div>
        <input
          className="form-control form-control-sm"
          style={{ maxWidth: 260 }}
          placeholder="Search client username or email..."
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
      </div>

      <div className="law-card overflow-hidden">
        {loading ? (
          <div className="text-center py-5">
            <div className="spinner-border text-primary" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-5 text-muted">
            <Users size={36} className="mb-2" />
            <h6>No clients found</h6>
          </div>
        ) : (
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light text-secondary small text-uppercase">
                <tr>
                  <th className="ps-4">Username</th>
                  <th>Email</th>
                  <th>Phone</th>
                  <th>Cases</th>
                  <th>Appointments</th>
                  <th>Joined</th>
                </tr>
              </thead>
              <tbody className="small">
                {filtered.map(c => (
                  <tr key={c.id}>
                    <td className="ps-4 fw-bold text-dark">{c.username}</td>
                    <td>{c.email || "—"}</td>
                    <td>{c.phone || "—"}</td>
                    <td><span className="badge bg-primary-subtle text-primary">{c.total_cases}</span></td>
                    <td><span className="badge bg-info-subtle text-info-emphasis">{c.total_appointments}</span></td>
                    <td>{new Date(c.date_joined).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </DashboardLayout>
  )
}

export default ClientsPage

