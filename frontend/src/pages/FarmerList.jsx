import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listFarmers, deleteFarmer } from '../api'

export default function FarmerList() {
  const [farmers, setFarmers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = () => {
    setLoading(true)
    listFarmers()
      .then(setFarmers)
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }

  useEffect(load, [])

  const handleDelete = async (id, name) => {
    if (!confirm(`Delete farmer "${name}" and all related data?`)) return
    try {
      await deleteFarmer(id)
      load()
    } catch (err) {
      alert('Failed: ' + err.message)
    }
  }

  if (error) return <div className="alert alert-error">{error}</div>
  if (loading) return <div className="loading">Loading farmers...</div>

  return (
    <div>
      <div className="page-header">
        <h1>Farmers ({farmers.length})</h1>
        <Link to="/farmers/new" className="btn btn-primary">+ Add Farmer</Link>
      </div>

      {farmers.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="emoji">👨‍🌾</div>
            <p>No farmers yet.</p>
            <Link to="/farmers/new" className="btn btn-primary" style={{ marginTop: 12 }}>+ Add Farmer</Link>
          </div>
        </div>
      ) : (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Phone</th>
                  <th>Location</th>
                  <th>Crop</th>
                  <th>Land</th>
                  <th>Progress</th>
                  <th>Calls</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {farmers.map(f => {
                  const total = f.checklist_stats?.total || 0
                  const done = f.checklist_stats?.done || 0
                  const pct = total > 0 ? Math.round((done / total) * 100) : 0
                  return (
                    <tr key={f.id}>
                      <td><Link to={`/farmers/${f.id}`} style={{ fontWeight: 500 }}>{f.name}</Link></td>
                      <td style={{ fontSize: '.85rem' }}>{f.phone}</td>
                      <td style={{ fontSize: '.85rem' }}>{f.location || '—'}</td>
                      <td>{f.crop ? <span className="cat-tag cat-sowing">{f.crop}</span> : '—'}</td>
                      <td style={{ fontSize: '.85rem' }}>{f.land_acres ? `${f.land_acres} ac` : '—'}</td>
                      <td style={{ minWidth: 120 }}>
                        {total > 0 ? (
                          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                            <div style={{ flex: 1, height: 5, background: '#e2e8f0', borderRadius: 3, overflow: 'hidden' }}>
                              <div style={{ height: '100%', width: `${pct}%`, background: '#16a34a', borderRadius: 3 }} />
                            </div>
                            <span style={{ fontSize: '.75rem', color: 'var(--text-muted)' }}>{pct}%</span>
                          </div>
                        ) : '—'}
                      </td>
                      <td style={{ textAlign: 'center' }}>{f.call_count || 0}</td>
                      <td>
                        <div style={{ display: 'flex', gap: 4 }}>
                          <Link to={`/farmers/${f.id}`} className="btn btn-outline btn-sm">View</Link>
                          <button className="btn btn-danger btn-sm" onClick={() => handleDelete(f.id, f.name)}>Delete</button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
