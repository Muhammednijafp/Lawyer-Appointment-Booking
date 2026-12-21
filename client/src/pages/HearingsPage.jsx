import { useCallback, useContext, useEffect, useState } from "react"
import { Calendar, Gavel, MapPin, Plus, Trash2 } from "lucide-react"
import { toast, ToastContainer } from "react-toastify"
import DashboardLayout from "../layouts/DashboardLayout"
import { AuthContext } from "../context/authContextInstance"
import { createHearing, deleteHearing, getCases, getHearings, updateHearing } from "../api/fetchApi"

const STATUS_BADGE = {
  Scheduled: { bg: "#E0F2FE", color: "#0369A1" },
  Completed: { bg: "#ECFDF5", color: "#047857" },
  Adjourned: { bg: "#FEF3C7", color: "#92400E" },
  Cancelled: { bg: "#FEE2E2", color: "#991B1B" },
}

function HearingsPage() {
  const { user } = useContext(AuthContext)
  const [hearings, setHearings] = useState([])
  const [cases, setCases] = useState([])
  const [loading, setLoading] = useState(true)
  const [showModal, setShowModal] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({
    case: "",
    title: "",
    court_name: "",
    judge_name: "",
    hearing_date: "",
    notes: "",
  })

  const canManage = user?.role === "LAWYER" || user?.role === "ADMIN"

  const loadData = useCallback(async () => {
    setLoading(true)
    try {
      const [hRes, cRes] = await Promise.all([getHearings(), getCases()])
      setHearings(Array.isArray(hRes.data) ? hRes.data : hRes.data.results || [])
      setCases(Array.isArray(cRes.data) ? cRes.data : cRes.data.results || [])
    } catch {
      toast.error("Failed to load court hearings.")
    }
    setLoading(false)
  }, [])

  useEffect(() => {
    const timer = setTimeout(() => {
      loadData()
    }, 0)
    return () => clearTimeout(timer)
  }, [loadData])

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!form.case || !form.title || !form.court_name || !form.hearing_date) {
      toast.error("Please fill all required hearing fields.")
      return
    }
    setSaving(true)
    try {
      const res = await createHearing(form)
      setHearings(prev => [res.data, ...prev])
      setShowModal(false)
      setForm({ case: "", title: "", court_name: "", judge_name: "", hearing_date: "", notes: "" })
      toast.success("Court hearing scheduled!")
    } catch (err) {
      toast.error(err.response?.data?.detail || "Could not schedule hearing.")
    }
    setSaving(false)
  }

  const handleStatusChange = async (id, status) => {
    try {
      const res = await updateHearing(id, { status })
      setHearings(prev => prev.map(h => (h.id === id ? res.data : h)))
      toast.success(`Hearing marked ${status}.`)
    } catch {
      toast.error("Failed to update hearing status.")
    }
  }

  const handleDelete = async (id) => {
    if (!window.confirm("Remove this hearing entry?")) return
    try {
      await deleteHearing(id)
      setHearings(prev => prev.filter(h => h.id !== id))
      toast.success("Hearing removed.")
    } catch {
      toast.error("Failed to remove hearing.")
    }
  }

  return (
    <DashboardLayout>
      <ToastContainer position="top-right" autoClose={3000} />

      <div className="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">
        <div>
          <h4 className="fw-bold mb-1 text-dark">Court Hearings &amp; Cause List</h4>
          <small className="text-muted">
            Track scheduled bench appearances, courtrooms, and hearing outcomes across cases.
          </small>
        </div>

        {canManage && (
          <button
            onClick={() => setShowModal(true)}
            className="btn btn-primary fw-bold d-flex align-items-center gap-2 px-3 py-2 rounded-3"
          >
            <Plus size={16} />
            <span>Schedule Hearing</span>
          </button>
        )}
      </div>

      {loading ? (
        <div className="text-center py-5">
          <div className="spinner-border text-primary" />
        </div>
      ) : hearings.length === 0 ? (
        <div className="law-card p-5 text-center">
          <Gavel size={36} className="text-secondary mb-2" />
          <h6 className="fw-bold text-dark">No Hearings Scheduled</h6>
          <p className="text-muted small mb-0">
            {canManage ? "Schedule a court hearing for any active case." : "Your advocate has not scheduled any hearings yet."}
          </p>
        </div>
      ) : (
        <div className="row g-3">
          {hearings.map(h => {
            const badge = STATUS_BADGE[h.status] || STATUS_BADGE.Scheduled
            return (
              <div key={h.id} className="col-lg-6">
                <div className="law-card p-4 h-100 d-flex flex-column gap-2">
                  <div className="d-flex justify-content-between align-items-start gap-2">
                    <div>
                      <h6 className="fw-bold text-dark mb-1">{h.title}</h6>
                      <small className="text-primary fw-semibold">{h.case_title}</small>
                    </div>
                    <span
                      className="badge rounded-pill px-2.5 py-1"
                      style={{ background: badge.bg, color: badge.color, fontSize: "11px" }}
                    >
                      {h.status}
                    </span>
                  </div>

                  <div className="d-flex flex-wrap gap-3 text-secondary small mt-1">
                    <span className="d-flex align-items-center gap-1">
                      <MapPin size={14} /> {h.court_name}
                    </span>
                    <span className="d-flex align-items-center gap-1">
                      <Calendar size={14} /> {new Date(h.hearing_date).toLocaleString()}
                    </span>
                  </div>

                  {h.judge_name && (
                    <small className="text-muted">Bench / Judge: <strong>{h.judge_name}</strong></small>
                  )}
                  {h.notes && <p className="text-secondary small mb-0">{h.notes}</p>}

                  {canManage && (
                    <div className="d-flex justify-content-between align-items-center pt-3 mt-auto border-top">
                      <select
                        value={h.status}
                        onChange={e => handleStatusChange(h.id, e.target.value)}
                        className="form-select form-select-sm w-auto"
                      >
                        {["Scheduled", "Completed", "Adjourned", "Cancelled"].map(s => (
                          <option key={s} value={s}>{s}</option>
                        ))}
                      </select>
                      <button
                        onClick={() => handleDelete(h.id)}
                        className="btn btn-sm btn-outline-danger d-flex align-items-center gap-1"
                      >
                        <Trash2 size={14} /> Remove
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {showModal && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            backgroundColor: "rgba(10, 17, 40, 0.65)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 2000,
            padding: 16,
          }}
          onClick={() => setShowModal(false)}
        >
          <div className="card law-card border-0 shadow-lg" style={{ width: "100%", maxWidth: 500 }} onClick={e => e.stopPropagation()}>
            <div className="p-4 border-bottom bg-dark text-white d-flex justify-content-between align-items-center">
              <h5 className="mb-0 fw-bold">Schedule Court Hearing</h5>
              <button onClick={() => setShowModal(false)} className="btn-close btn-close-white" />
            </div>
            <form onSubmit={handleCreate} className="p-4">
              <div className="mb-3">
                <label className="form-label small fw-bold">Case *</label>
                <select
                  className="form-select"
                  value={form.case}
                  onChange={e => setForm(p => ({ ...p, case: e.target.value }))}
                  required
                >
                  <option value="">-- Select Case --</option>
                  {cases.map(c => (
                    <option key={c.id} value={c.id}>#{c.id} - {c.title}</option>
                  ))}
                </select>
              </div>
              <div className="mb-3">
                <label className="form-label small fw-bold">Hearing Title *</label>
                <input
                  className="form-control"
                  placeholder="e.g. Admission & Interim Stay Argument"
                  value={form.title}
                  onChange={e => setForm(p => ({ ...p, title: e.target.value }))}
                  required
                />
              </div>
              <div className="row g-2 mb-3">
                <div className="col-6">
                  <label className="form-label small fw-bold">Court Name *</label>
                  <input
                    className="form-control"
                    placeholder="e.g. High Court of Kerala"
                    value={form.court_name}
                    onChange={e => setForm(p => ({ ...p, court_name: e.target.value }))}
                    required
                  />
                </div>
                <div className="col-6">
                  <label className="form-label small fw-bold">Judge / Bench</label>
                  <input
                    className="form-control"
                    placeholder="Optional"
                    value={form.judge_name}
                    onChange={e => setForm(p => ({ ...p, judge_name: e.target.value }))}
                  />
                </div>
              </div>
              <div className="mb-3">
                <label className="form-label small fw-bold">Date &amp; Time *</label>
                <input
                  type="datetime-local"
                  className="form-control"
                  value={form.hearing_date}
                  onChange={e => setForm(p => ({ ...p, hearing_date: e.target.value }))}
                  required
                />
              </div>
              <div className="mb-4">
                <label className="form-label small fw-bold">Hearing Notes</label>
                <textarea
                  rows={2}
                  className="form-control"
                  value={form.notes}
                  onChange={e => setForm(p => ({ ...p, notes: e.target.value }))}
                />
              </div>
              <div className="d-flex justify-content-end gap-2">
                <button type="button" onClick={() => setShowModal(false)} className="btn btn-sm btn-outline-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={saving} className="btn btn-sm btn-primary fw-bold px-4">
                  {saving ? "Saving..." : "Save Hearing"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </DashboardLayout>
  )
}

export default HearingsPage
