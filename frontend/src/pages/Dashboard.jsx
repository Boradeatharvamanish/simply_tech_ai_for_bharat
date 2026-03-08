function Dashboard({ user }) {
  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Welcome back, {user.email}!</h1>
        <p className="role-subtitle">
          {user.role === 'creator' ? '🎬 Creator Dashboard' : '🏢 Brand Dashboard'}
        </p>
      </div>

      <div className="quick-actions">
        <h2>Quick Actions</h2>
        <div className="actions-grid">
          {user.role === 'creator' ? (
            <>
              <a href="/matches" className="action-card">
                <span className="action-icon">🎯</span>
                <h3>View Matches</h3>
                <p>See campaigns matched to your profile</p>
              </a>
              
              <a href="/generate-content" className="action-card">
                <span className="action-icon">✨</span>
                <h3>Generate Content</h3>
                <p>AI-powered script generation</p>
              </a>
              
              <a href="/trends" className="action-card">
                <span className="action-icon">📈</span>
                <h3>Trending Topics</h3>
                <p>Discover what's trending now</p>
              </a>
            </>
          ) : (
            <>
              <a href="/creators" className="action-card">
                <span className="action-icon">👥</span>
                <h3>View Creators</h3>
                <p>See matched creators for your campaigns</p>
              </a>
              
              <a href="/campaigns" className="action-card">
                <span className="action-icon">📢</span>
                <h3>My Campaigns</h3>
                <p>Manage your active campaigns</p>
              </a>
              
              <a href="/create-assignment" className="action-card">
                <span className="action-icon">➕</span>
                <h3>Create Assignment</h3>
                <p>Send assignment to a creator</p>
              </a>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

export default Dashboard
