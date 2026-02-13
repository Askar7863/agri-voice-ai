import { useEffect, useState, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getFarmer, updateFarmer, triggerCall, getChecklist, getCallHistory } from '../api'
import FarmerForm from '../components/FarmerForm'
import ChecklistView from '../components/ChecklistView'
import CallHistory from '../components/CallHistory'

export default function FarmerDetail() {
  const { id } = useParams()
  const [farmer, setFarmer] = useState(null)
  const [checklist, setChecklist] = useState([])
  const [calls, setCalls] = useState([])
  const [tab, setTab] = useState('checklist')
  const [editing, setEditing] = useState(false)
  const [calling, setCalling] = useState(false)
  const [callMsg, setCallMsg] = useState('')
  const [error, setError] = useState('')

  const loadAll = useCallback(async () => {
    try {
      const [f, ck, ch] = await Promise.all([
        getFarmer(id),
        getChecklist(id),
        getCallHistory(id),
      ])
      setFarmer(f)
      setChecklist(Array.isArray(ck) ? ck : [])
      setCalls(Array.isArray(ch) ? ch : [])
    } catch (err) {
      setError(err.message)
    }
  }, [id])

  useEffect(() => { loadAll() }, [loadAll])

  const handleUpdate = async (data) => {
    try {
      const updated = await updateFarmer(id, data)
      setFarmer(updated)
      setEditing(false)
      loadAll()
    } catch (err) {
      alert('Failed: ' + err.message)
    }
  }

  const handleCall = async () => {
    setCalling(true)
    setCallMsg('')
    try {
      const res = await triggerCall(id)
      setCallMsg(`Call initiated! SID: ${res.call_sid} — ${res.questions_count} questions will be asked. The checklist will update automatically after the call.`)
      // Auto-refresh after some time to pick up changes
      setTimeout(loadAll, 30000)
      setTimeout(loadAll, 60000)
      setTimeout(loadAll, 120000)
    } catch (err) {
      setCallMsg('Call failed: ' + err.message)
    }
    setCalling(false)
  }

  if (error) return <div className="alert alert-error">{error}</div>
  if (!farmer) return <div className="loading">Loading farmer details...</div>

  const completedTasks = checklist.filter(i => i.status === 'done' || i.status === 'skipped').length
  const totalTasks = checklist.length

  return (
    <div>
      <Link to="/farmers" className="back-link">← All Farmers</Link>

      {/* Header with call button */}
      <div className="page-header">
        <div>
          <h1>{farmer.name}</h1>
          <span style={{ color: 'var(--text-muted)', fontSize: '.9rem' }}>
            {farmer.phone} · {farmer.crop || 'No crop set'} · {farmer.location || 'No location'}
            {totalTasks > 0 && ` · ${completedTasks}/${totalTasks} tasks done`}
          </span>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <button className="btn btn-outline btn-sm" onClick={() => setEditing(!editing)}>
            {editing ? 'Cancel' : '✏️ Edit'}
          </button>
          <button className="btn btn-call" onClick={handleCall} disabled={calling}>
            {calling ? '📞 Calling...' : '📞 Call Farmer'}
          </button>
        </div>
      </div>

      {/* Call message */}
      {callMsg && (
        <div className={`alert ${callMsg.includes('failed') ? 'alert-error' : 'alert-success'}`}>
          {callMsg}
        </div>
      )}

      {/* Edit form */}
      {editing && (
        <div className="card">
          <h2 style={{ fontSize: '1rem', marginBottom: 12 }}>Edit Profile</h2>
          <FarmerForm initial={farmer} onSubmit={handleUpdate} submitLabel="Save Changes" />
        </div>
      )}

      {/* Farmer info strip (not editing) */}
      {!editing && (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div className="farmer-info-grid">
            <div className="farmer-info-item">
              <div className="label">Crop</div>
              <div className="value">{farmer.crop || '—'}</div>
            </div>
            <div className="farmer-info-item">
              <div className="label">Land</div>
              <div className="value">{farmer.land_acres ? `${farmer.land_acres} acres` : '—'}</div>
            </div>
            <div className="farmer-info-item">
              <div className="label">Irrigation</div>
              <div className="value">{farmer.irrigation_mode || '—'}</div>
            </div>
            <div className="farmer-info-item">
              <div className="label">Soil</div>
              <div className="value">{farmer.soil_type || '—'}</div>
            </div>
            <div className="farmer-info-item">
              <div className="label">Sowing Date</div>
              <div className="value">{farmer.sowing_date || '—'}</div>
            </div>
            <div className="farmer-info-item">
              <div className="label">Calls Made</div>
              <div className="value">{farmer.call_count || 0}</div>
            </div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="tabs">
        <div className={`tab ${tab === 'checklist' ? 'active' : ''}`} onClick={() => setTab('checklist')}>
          📋 Checklist ({checklist.length})
        </div>
        <div className={`tab ${tab === 'calls' ? 'active' : ''}`} onClick={() => setTab('calls')}>
          📞 Call History ({calls.length})
        </div>
      </div>

      {tab === 'checklist' && (
        <ChecklistView farmerId={id} items={checklist} onRefresh={loadAll} />
      )}

      {tab === 'calls' && (
        <CallHistory calls={calls} />
      )}
    </div>
  )
}
