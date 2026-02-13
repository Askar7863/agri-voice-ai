import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import Dashboard from './pages/Dashboard'
import FarmerList from './pages/FarmerList'
import FarmerDetail from './pages/FarmerDetail'
import AddFarmer from './pages/AddFarmer'

export default function App() {
  return (
    <div className="app-layout">
      <Navbar />
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/farmers" element={<FarmerList />} />
          <Route path="/farmers/new" element={<AddFarmer />} />
          <Route path="/farmers/:id" element={<FarmerDetail />} />
        </Routes>
      </main>
    </div>
  )
}
