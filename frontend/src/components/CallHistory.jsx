export default function CallHistory({ calls }) {
  if (!calls || calls.length === 0) {
    return (
      <div style={{ padding: 40, textAlign: 'center', color: 'var(--text-muted)' }}>
        <div style={{ fontSize: '2.5rem', marginBottom: 8 }}>📞</div>
        <p>No calls made yet. Click "Call Farmer" to start.</p>
      </div>
    )
  }

  return (
    <div>
      {calls.map((call, i) => (
        <div key={call.call_sid || i} className="call-card">
          <div className="call-card-header">
            <div>
              <span className={`badge badge-${call.status === 'completed' ? 'done' : 'at-risk'}`}>
                {call.status}
              </span>
              <span style={{ marginLeft: 8, fontWeight: 600, fontSize: '.9rem' }}>
                Call #{calls.length - i}
              </span>
            </div>
            <div className="call-meta" style={{ display: 'flex', gap: 12, fontSize: '.82rem', color: 'var(--text-muted)' }}>
              <span>📅 {new Date(call.timestamp).toLocaleString('en-IN')}</span>
              <span>⏱ {call.duration_seconds ? `${call.duration_seconds}s` : '—'}</span>
              <span>❓ {call.questions_asked || 0} questions</span>
            </div>
          </div>

          {/* Responses */}
          {call.responses && call.responses.length > 0 && (
            <div style={{ margin: '8px 0' }}>
              <table style={{ width: '100%', fontSize: '.82rem', borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: '#f8fafc' }}>
                    <th style={{ padding: '4px 8px', textAlign: 'left', fontWeight: 600, fontSize: '.72rem', textTransform: 'uppercase', color: 'var(--text-muted)' }}>Question</th>
                    <th style={{ padding: '4px 8px', textAlign: 'left', fontWeight: 600, fontSize: '.72rem', textTransform: 'uppercase', color: 'var(--text-muted)', width: 120 }}>Answer</th>
                  </tr>
                </thead>
                <tbody>
                  {call.responses.map((r, j) => (
                    <tr key={j} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '6px 8px' }}>{r.question}</td>
                      <td style={{ padding: '6px 8px' }}>
                        <span className={`badge ${
                          r.answer === 'Yes' ? 'badge-done' :
                          r.answer === 'No' ? 'badge-at-risk' :
                          r.answer === 'Partially' ? 'badge-in-progress' :
                          'badge-pending'
                        }`}>
                          {r.answer}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Checklist changes */}
          {call.checklist_changes && call.checklist_changes.length > 0 && (
            <ul className="changes-list">
              {call.checklist_changes.map((c, j) => (
                <li key={j}>{c}</li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </div>
  )
}
