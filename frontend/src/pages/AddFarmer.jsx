import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { createFarmer } from '../api'
import FarmerForm from '../components/FarmerForm'

export default function AddFarmer() {
  const navigate = useNavigate()
  const [error, setError] = useState('')

  const handleSubmit = async (data) => {
    try {
      const farmer = await createFarmer(data)
      navigate(`/farmers/${farmer.id}`)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div>
      <a href="#" className="back-link" onClick={(e) => { e.preventDefault(); navigate(-1) }}>
        ← Back
      </a>
      <div className="page-header">
        <h1>Add Farmer</h1>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      <div className="card">
        <FarmerForm onSubmit={handleSubmit} submitLabel="Create Farmer" />
      </div>
    </div>
  )
}
