import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getDashboardStats, listFarmers } from '../api'
import StatsCard from '../components/StatsCard'

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [farmers, setFarmers] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([getDashboardStats(), listFarmers()])
      .then(([s, f]) => { setStats(s); setFarmers(f) })
      .catch(err => setError(err.message))
  }, [])

  if (error) return <div className="alert alert-error">{error}</div>
  if (!stats) return <div className="loading">Loading dashboard...</div>

  const completionPct = stats.total_checklist_items > 0
    ? Math.round((stats.done_items / stats.total_checklist_items) * 100)
    : 0

  return (
    <div>
      <div className="page-header">
        <h1>Dashboard</h1>
        <Link to="/farmers/new" className="btn btn-primary">+ Add Farmer</Link>
      </div>

      <div className="stats-grid">
        <StatsCard label="Total Farmers" value={stats.total_farmers} color="#2563eb" />
        <StatsCard label="Total Calls" value={stats.total_calls} color="#7c3aed" />
        <StatsCard label="Completion" value={`${completionPct}%`} color="#16a34a" />
        <StatsCard label="Pending Tasks" value={stats.pending_items} color="#f59e0b" />
        <StatsCard label="At Risk" value={stats.at_risk_items} color="#dc2626" />
        <StatsCard label="Done Tasks" value={stats.done_items} color="#16a34a" />
      </div>

      {farmers.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ padding: '14px 16px', borderBottom: '1px solid var(--border)', background: '#f8fafc' }}>
            <h2 style={{ fontSize: '.95rem', fontWeight: 600 }}>All Farmers</h2>
          </div>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Phone</th>
                  <th>Crop</th>
                  <th>Location</th>
                  <th>Progress</th>
                  <th>Calls</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {farmers.map(f => {
                  const ckTotal = f.checklist_stats?.total || 0
                  const ckDone = f.checklist_stats?.done || 0
                  const pct = ckTotal > 0 ? Math.round((ckDone / ckTotal) * 100) : 0
                  return (
                    <tr key={f.id}>
                      <td><Link to={`/farmers/${f.id}`} style={{ fontWeight: 500 }}>{f.name}</Link></td>
                      <td style={{ fontSize: '.85rem', color: 'var(--text-muted)' }}>{f.phone}</td>
                      <td>
                        {f.crop ? <span className={`cat-tag cat-sowing`}>{f.crop}</span> : '—'}
                      </td>
                      <td style={{ fontSize: '.85rem' }}>{f.location || '—'}</td>
                      <td style={{ minWidth: 140 }}>
                        {ckTotal > 0 ? (
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <div style={{ flex: 1, height: 6, background: '#e2e8f0', borderRadius: 3, overflow: 'hidden' }}>
                              <div style={{ height: '100%', width: `${pct}%`, background: '#16a34a', borderRadius: 3 }} />
                            </div>
                            <span style={{ fontSize: '.78rem', color: 'var(--text-muted)', minWidth: 45 }}>{ckDone}/{ckTotal}</span>
                            {(f.checklist_stats?.at_risk || 0) > 0 && (
                              <span className="badge badge-at-risk" style={{ fontSize: '.68rem' }}>{f.checklist_stats.at_risk} ⚠</span>
                            )}
                          </div>
                        ) : (
                          <span style={{ color: 'var(--text-muted)', fontSize: '.82rem' }}>No plan</span>
                        )}
                      </td>
                      <td style={{ textAlign: 'center' }}>{f.call_count || 0}</td>
                      <td>
                        <Link to={`/farmers/${f.id}`} className="btn btn-outline btn-sm">View →</Link>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="card">
          <div className="empty-state">
            <div className="emoji">🌱</div>
            <p>No farmers added yet.</p>
            <Link to="/farmers/new" className="btn btn-primary" style={{ marginTop: 12 }}>+ Add Farmer</Link>
          </div>
        </div>
      )}
    </div>
  )
}
