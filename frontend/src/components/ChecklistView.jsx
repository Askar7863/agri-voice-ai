import { useState, useMemo } from 'react'
import { updateChecklistItem, generateChecklist } from '../api'

const STATUS_OPTIONS = ['pending', 'in_progress', 'done', 'skipped']
const STATUS_LABELS = { pending: 'Pending', in_progress: 'In Progress', done: 'Done', skipped: 'Skipped', at_risk: 'At Risk' }
const ALL_FILTERS = ['all', 'pending', 'in_progress', 'done', 'at_risk', 'skipped']

function getDueDateClass(dateStr) {
  if (!dateStr) return ''
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const due = new Date(dateStr + 'T00:00:00')
  const diff = Math.floor((due - today) / 86400000)
  if (diff < 0) return 'overdue'
  if (diff === 0) return 'today'
  return 'upcoming'
}

function formatDate(dateStr) {
  if (!dateStr) return '—'
  const d = new Date(dateStr + 'T00:00:00')
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
}

export default function ChecklistView({ farmerId, items, onRefresh }) {
  const [updating, setUpdating] = useState(null)
  const [regenerating, setRegenerating] = useState(false)
  const [filter, setFilter] = useState('all')

  const handleStatusChange = async (itemId, newStatus) => {
    setUpdating(itemId)
    try {
      await updateChecklistItem(farmerId, itemId, { status: newStatus })
      onRefresh()
    } catch (err) {
      alert('Failed to update: ' + err.message)
    }
    setUpdating(null)
  }

  const handleRegenerate = async () => {
    if (!confirm('Recalculate checklist? Done/skipped items will be preserved.')) return
    setRegenerating(true)
    try {
      await generateChecklist(farmerId, true)
      onRefresh()
    } catch (err) {
      alert('Failed: ' + err.message)
    }
    setRegenerating(false)
  }

  const stats = useMemo(() => {
    if (!items) return { total: 0, done: 0, pending: 0, at_risk: 0, in_progress: 0, skipped: 0, pct: 0 }
    const s = { total: items.length, done: 0, pending: 0, at_risk: 0, in_progress: 0, skipped: 0 }
    items.forEach(i => { s[i.status] = (s[i.status] || 0) + 1 })
    // Calculate completion %: done + skipped count as completed
    const completed = s.done + s.skipped
    s.pct = s.total > 0 ? Math.round((completed / s.total) * 100) : 0
    return s
  }, [items])

  const filtered = useMemo(() => {
    if (!items) return []
    if (filter === 'all') return items
    return items.filter(i => i.status === filter)
  }, [items, filter])

  // Empty state
  if (!items || items.length === 0) {
    return (
      <div className="sheet-wrapper">
        <div style={{ padding: 40, textAlign: 'center', color: 'var(--text-muted)' }}>
          <div style={{ fontSize: '2.5rem', marginBottom: 8 }}>📋</div>
          <p style={{ marginBottom: 12 }}>No checklist generated yet.</p>
          <button className="btn btn-primary" onClick={async () => {
            try { await generateChecklist(farmerId); onRefresh() }
            catch (err) { alert(err.message) }
          }}>
            Generate Farming Plan
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="sheet-wrapper">
      {/* Toolbar */}
      <div className="sheet-toolbar">
        <h2>📋 Farming Checklist</h2>
        <div className="toolbar-actions">
          <div className="sheet-filter">
            {ALL_FILTERS.map(f => (
              <button
                key={f}
                className={`filter-btn ${filter === f ? 'active' : ''}`}
                onClick={() => setFilter(f)}
              >
                {f === 'all' ? `All (${stats.total})` :
                 f === 'at_risk' ? `At Risk (${stats.at_risk})` :
                 `${STATUS_LABELS[f] || f} (${stats[f] || 0})`}
              </button>
            ))}
          </div>
          <button className="btn btn-outline btn-sm" onClick={handleRegenerate} disabled={regenerating}>
            {regenerating ? '...' : '↻ Recalculate'}
          </button>
        </div>
      </div>

      {/* Progress bar */}
      <div className="progress-bar-container">
        <span className="progress-label">{stats.pct}%</span>
        <div className="progress-bar-track">
          <div className="progress-bar-fill" style={{ width: `${stats.pct}%` }} />
        </div>
        <div className="progress-stats">
          <span className="done-count">{stats.done} done</span>
          <span className="pending-count">{stats.pending + stats.in_progress} remaining</span>
          {stats.at_risk > 0 && <span className="risk-count">{stats.at_risk} at risk</span>}
        </div>
      </div>

      {/* Sheet table */}
      <div className="sheet-scroll">
        <table className="sheet-table">
          <thead>
            <tr>
              <th className="col-num">#</th>
              <th className="col-status">Status</th>
              <th>Task</th>
              <th className="col-category">Category</th>
              <th className="col-due">Due Date</th>
              <th className="col-priority">Priority</th>
              <th className="col-source">Source</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((item, idx) => {
              const dueCls = getDueDateClass(item.due_date)
              return (
                <tr key={item.id} className={`row-${item.status}`}>
                  <td className="col-num">{idx + 1}</td>
                  <td>
                    <select
                      className={`status-select s-${item.status}`}
                      value={item.status}
                      onChange={e => handleStatusChange(item.id, e.target.value)}
                      disabled={updating === item.id}
                    >
                      {STATUS_OPTIONS.map(s => (
                        <option key={s} value={s}>{STATUS_LABELS[s]}</option>
                      ))}
                      {item.status === 'at_risk' && <option value="at_risk">At Risk</option>}
                    </select>
                  </td>
                  <td className="col-task">
                    {item.task}
                    {item.notes && (
                      <div style={{ fontSize: '.75rem', color: 'var(--text-muted)', marginTop: 2 }}>
                        {item.notes}
                      </div>
                    )}
                  </td>
                  <td>
                    <span className={`cat-tag cat-${item.category || 'general'}`}>
                      {item.category || 'general'}
                    </span>
                  </td>
                  <td>
                    <span className={`due-date ${dueCls}`}>
                      {dueCls === 'overdue' && '⚠ '}
                      {dueCls === 'today' && '📅 '}
                      {formatDate(item.due_date)}
                    </span>
                  </td>
                  <td>
                    <span className={`priority-dot p-${item.priority || 'medium'}`}>
                      {item.priority || 'medium'}
                    </span>
                  </td>
                  <td>
                    <span className={`source-tag ${item.source === 'call_update' ? 'from-call' : ''}`}>
                      {item.source === 'call_update' ? '📞 Call' : 'Plan'}
                    </span>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
