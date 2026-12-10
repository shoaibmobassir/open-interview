import { Link, Navigate, NavLink, Route, Routes } from "react-router-dom";
import { Home } from "./pages/Home";
import { Setup } from "./pages/Setup";
import { Room } from "./pages/Room";
import { ReportPage } from "./pages/Report";
import { Dashboard } from "./pages/Dashboard";
import { Insights } from "./pages/Insights";

export default function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="brand-mark">OpenInterview</span>
          <span className="brand-tag">open-source interview gym</span>
        </Link>
        <nav className="top-nav">
          <NavLink className={({ isActive }) => `pill nav-pill${isActive ? " active" : ""}`} to="/setup">
            Practice
          </NavLink>
          <NavLink className={({ isActive }) => `pill nav-pill${isActive ? " active" : ""}`} to="/insights">
            Prep
          </NavLink>
          <NavLink className={({ isActive }) => `pill nav-pill${isActive ? " active" : ""}`} to="/dashboard">
            Skills
          </NavLink>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/setup" element={<Setup />} />
        <Route path="/insights" element={<Insights />} />
        <Route path="/room/:sessionId" element={<Room />} />
        <Route path="/report/:sessionId" element={<ReportPage />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
