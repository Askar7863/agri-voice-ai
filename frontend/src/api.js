const API = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  const data = await res.json()
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`)
  return data
}

// ── Farmers ─────────────────────────────────────────────────────────────────
export const listFarmers = () => request('/farmers')
export const getFarmer = (id) => request(`/farmers/${id}`)
export const createFarmer = (data) => request('/farmers', { method: 'POST', body: JSON.stringify(data) })
export const updateFarmer = (id, data) => request(`/farmers/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteFarmer = (id) => request(`/farmers/${id}`, { method: 'DELETE' })

// ── Checklists ──────────────────────────────────────────────────────────────
export const getChecklist = (farmerId) => request(`/farmers/${farmerId}/checklist`)
export const generateChecklist = (farmerId, recalculate = false) =>
  request(`/farmers/${farmerId}/checklist`, {
    method: 'POST',
    body: JSON.stringify({ recalculate }),
  })
export const updateChecklistItem = (farmerId, itemId, data) =>
  request(`/farmers/${farmerId}/checklist/${itemId}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  })

// ── Calls ───────────────────────────────────────────────────────────────────
export const triggerCall = (farmerId) =>
  request(`/farmers/${farmerId}/call`, { method: 'POST' })
export const getCallHistory = (farmerId) =>
  request(`/farmers/${farmerId}/calls`)

// ── Dashboard ───────────────────────────────────────────────────────────────
export const getDashboardStats = () => request('/dashboard/stats')
