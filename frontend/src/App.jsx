import { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Link, Navigate } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import Creators from './pages/Creators'
import Campaigns from './pages/Campaigns'
import CreateCampaign from './pages/CreateCampaign'
import Matches from './pages/Matches'
import Trends from './pages/Trends'
import Login from './pages/Login'
import Register from './pages/Register'
import CreateAssignment from './pages/CreateAssignment'
import GenerateContent from './pages/GenerateContent'
import VideoAnalytics from './pages/VideoAnalytics'
import Assignments from './pages/Assignments'
import Inbox from './pages/Inbox'
import Profile from './pages/Profile'
import CreatorProfileView from './pages/CreatorProfileView'
import './App.css'

function App() {
  const [user, setUser] = useState(null)
  const [showRegister, setShowRegister] = useState(false)

  useEffect(() => {
    const storedUser = localStorage.getItem('user')
    if (storedUser) {
      setUser(JSON.parse(storedUser))
    }
  }, [])

  const handleLogin = (userData) => {
    setUser(userData)
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    setUser(null)
  }

  return (
    <Router>
      {!user ? (
        showRegister ? (
          <Register onRegisterSuccess={() => setShowRegister(false)} />
        ) : (
          <Login onLogin={handleLogin} onSwitchToRegister={() => setShowRegister(true)} />
        )
      ) : (
        <div className="app">
          <nav className="navbar">
            <div className="nav-container">
              <h1 className="logo">
                🎯 Creator-Brand Platform
                <span className="role-badge">{user.role === 'creator' ? '🎬 Creator' : '🏢 Brand'}</span>
              </h1>
              <div className="nav-links">
                <Link to="/" className="nav-link">Dashboard</Link>
                
                {user.role === 'creator' && (
                  <>
                    <Link to="/matches" className="nav-link">My Matches</Link>
                    <Link to="/assignments" className="nav-link">Assignments</Link>
                    <Link to="/generate-content" className="nav-link">Content Studio</Link>
                    <Link to="/video-analytics" className="nav-link">📊 Video Analytics</Link>
                    <Link to="/trends" className="nav-link">Trends</Link>
                    <Link to="/inbox" className="nav-link">Inbox</Link>
                    <Link to="/profile" className="nav-link">👤 Profile</Link>
                  </>
                )}
                
                {user.role === 'brand' && (
                  <>
                    <Link to="/creators" className="nav-link">Matched Creators</Link>
                    <Link to="/campaigns" className="nav-link">My Campaigns</Link>
                    <Link to="/assignments" className="nav-link">Assignments</Link>
                    <Link to="/inbox" className="nav-link">Inbox</Link>
                    <Link to="/create-assignment" className="nav-link">Create Assignment</Link>
                    <Link to="/profile" className="nav-link">👤 Profile</Link>
                  </>
                )}
              </div>
            </div>
          </nav>

          <main className="main-content">
            <Routes>
              <Route path="/" element={<Dashboard user={user} />} />
              <Route path="/profile" element={<Profile user={user} onLogout={handleLogout} />} />
              <Route path="/creator-profile/:creatorId" element={<CreatorProfileView user={user} />} />
              
              {user.role === 'creator' && (
                <>
                  <Route path="/matches" element={<Matches user={user} />} />
                  <Route path="/assignments" element={<Assignments user={user} />} />
                  <Route path="/generate-content" element={<GenerateContent user={user} />} />
                  <Route path="/video-analytics" element={<VideoAnalytics user={user} />} />
                  <Route path="/trends" element={<Trends user={user} />} />
                  <Route path="/inbox" element={<Inbox user={user} />} />
                </>
              )}
              
              {user.role === 'brand' && (
                <>
                  <Route path="/creators" element={<Creators user={user} />} />
                  <Route path="/campaigns" element={<Campaigns user={user} />} />
                  <Route path="/create-campaign" element={<CreateCampaign user={user} />} />
                  <Route path="/assignments" element={<Assignments user={user} />} />
                  <Route path="/inbox" element={<Inbox user={user} />} />
                  <Route path="/create-assignment" element={<CreateAssignment user={user} />} />
                </>
              )}
              
              <Route path="*" element={<Navigate to="/" />} />
            </Routes>
          </main>

          <footer className="footer">
            <p>© 2024 Creator-Brand Matching Platform | Powered by AWS & AI</p>
          </footer>
        </div>
      )}
    </Router>
  )
}

export default App
