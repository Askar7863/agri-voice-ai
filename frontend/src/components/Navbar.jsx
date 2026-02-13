import { NavLink } from 'react-router-dom'

export default function Navbar() {
  return (
    <header className="navbar">
      <div className="brand">🌾 FarmTrack</div>
      <nav>
        <NavLink to="/" end className={({ isActive }) => isActive ? 'active' : ''}>
          Dashboard
        </NavLink>
        <NavLink to="/farmers" className={({ isActive }) => isActive ? 'active' : ''}>
          Farmers
        </NavLink>
        <NavLink to="/farmers/new" className={({ isActive }) => isActive ? 'active' : ''}>
          + Add
        </NavLink>
      </nav>
    </header>
  )
}
