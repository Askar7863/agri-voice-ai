import { useState } from 'react'

const CROPS = ['', 'Rice', 'Wheat', 'Sugarcane', 'Cotton', 'Vegetables']
const IRRIGATION_MODES = ['', 'Drip', 'Sprinkler', 'Flood', 'Rainfed']
const SOIL_TYPES = ['', 'Clay', 'Loam', 'Sandy', 'Silt', 'Black Cotton', 'Red']

export default function FarmerForm({ initial, onSubmit, submitLabel }) {
  const [form, setForm] = useState({
    name: '',
    phone: '',
    location: '',
    land_acres: '',
    crop: '',
    irrigation_mode: '',
    soil_type: '',
    sowing_date: '',
    ...initial,
  })

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value })
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    const data = { ...form }
    if (data.land_acres) data.land_acres = parseFloat(data.land_acres)
    onSubmit(data)
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="form-row">
        <div className="form-group">
          <label>Name *</label>
          <input name="name" value={form.name} onChange={handleChange} required />
        </div>
        <div className="form-group">
          <label>Phone *</label>
          <input name="phone" value={form.phone} onChange={handleChange} required
            placeholder="+917373362186" />
        </div>
      </div>

      <div className="form-row">
        <div className="form-group">
          <label>Location</label>
          <input name="location" value={form.location} onChange={handleChange}
            placeholder="Village / District" />
        </div>
        <div className="form-group">
          <label>Land (acres)</label>
          <input name="land_acres" type="number" step="0.5" min="0"
            value={form.land_acres} onChange={handleChange} />
        </div>
      </div>

      <div className="form-row">
        <div className="form-group">
          <label>Crop</label>
          <select name="crop" value={form.crop} onChange={handleChange}>
            {CROPS.map(c => <option key={c} value={c}>{c || '— Select —'}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Irrigation Mode</label>
          <select name="irrigation_mode" value={form.irrigation_mode} onChange={handleChange}>
            {IRRIGATION_MODES.map(m => <option key={m} value={m}>{m || '— Select —'}</option>)}
          </select>
        </div>
      </div>

      <div className="form-row">
        <div className="form-group">
          <label>Soil Type</label>
          <select name="soil_type" value={form.soil_type} onChange={handleChange}>
            {SOIL_TYPES.map(s => <option key={s} value={s}>{s || '— Select —'}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Sowing Date</label>
          <input name="sowing_date" type="date" value={form.sowing_date}
            onChange={handleChange} />
        </div>
      </div>

      <button type="submit" className="btn btn-primary" style={{ marginTop: 8 }}>
        {submitLabel || 'Save'}
      </button>
    </form>
  )
}
