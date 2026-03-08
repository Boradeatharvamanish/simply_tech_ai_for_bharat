import { useState, useEffect } from 'react'
import { getTrends, getMatchedTrends } from '../api'

function Trends({ user }) {
  const [trends, setTrends] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedTrend, setSelectedTrend] = useState(null)

  useEffect(() => {
    loadTrends()
  }, [user])

  const loadTrends = async () => {
    try {
      setLoading(true)
      // Try to get matched trends first, fallback to all trends
      let response
      try {
        response = await getMatchedTrends(user.id)
      } catch {
        response = await getTrends()
      }
      
      // Handle both array and object responses
      const trendsData = Array.isArray(response.data) ? response.data : (response.data?.trends || [])
      setTrends(trendsData)
    } catch (error) {
      console.error('Error loading trends:', error)
      setTrends([])
    } finally {
      setLoading(false)
    }
  }

  const closeModal = () => {
    setSelectedTrend(null)
  }

  if (loading) {
    return <div className="loading">Loading trends...</div>
  }

  return (
    <div className="trends-page">
      <div className="page-header">
        <h1>📈 Trending Topics</h1>
        <p>Discover what's trending in your niche</p>
      </div>

      {trends.length === 0 ? (
        <div className="empty-state">
          <p>No trends available</p>
        </div>
      ) : (
        <div className="trends-grid">
          {trends.map((trend) => (
            <div key={trend.trend_id} className="trend-card">
              <div className="trend-header">
                <h3>{trend.topic || trend.trend_name}</h3>
                <div className="trend-score">
                  <span className="fire-icon">🔥</span>
                  <span className="score-value">{Math.round((trend.trend_score || trend.popularity_score || 80))}%</span>
                </div>
              </div>
              
              <div className="trend-details">
                <p className="trend-category">
                  <span className="category-badge">{trend.category || 'General'}</span>
                  {trend.sub_niche && (
                    <span className="sub-niche-badge" style={{marginLeft: '8px', background: '#e0f2fe', color: '#0369a1', padding: '4px 8px', borderRadius: '4px', fontSize: '12px'}}>
                      {trend.sub_niche}
                    </span>
                  )}
                </p>
                {trend.specific_topic && (
                  <p style={{fontSize: '13px', color: '#667eea', fontWeight: '600', marginTop: '8px'}}>
                    💡 {trend.specific_topic}
                  </p>
                )}
                <p className="trend-description">
                  {trend.description || 'Trending topic in your category'}
                </p>
              </div>
              
              <div className="trend-stats">
                <div className="stat">
                  <span className="stat-icon">📊</span>
                  <span className="stat-label">Engagement</span>
                  <span className="stat-value">{trend.engagement_level || 'High'}</span>
                </div>
                <div className="stat">
                  <span className="stat-icon">⏰</span>
                  <span className="stat-label">Velocity</span>
                  <span className="stat-value">{trend.velocity || 'Rising'}</span>
                </div>
              </div>
              
              <div className="trend-actions">
                <button 
                  onClick={() => setSelectedTrend(trend)}
                  className="btn-primary"
                >
                  View Details
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedTrend && (
        <div className="modal-overlay" onClick={closeModal}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={closeModal}>×</button>
            
            <h2>📈 Trend Analysis</h2>
            <h3>{selectedTrend.topic || selectedTrend.trend_name}</h3>
            
            <div className="trend-full-details">
              <div className="trend-score-section">
                <div className="score-display">
                  <span className="fire-icon large">🔥</span>
                  <span className="score-number">{Math.round((selectedTrend.trend_score || selectedTrend.popularity_score || 80))}%</span>
                  <span className="score-label">Trending Score</span>
                </div>
              </div>
              
              {selectedTrend.sub_niche && (
                <div className="detail-section">
                  <h4>🎯 Niche Category</h4>
                  <p><strong>{selectedTrend.sub_niche}</strong></p>
                  {selectedTrend.specific_topic && (
                    <p style={{marginTop: '8px', color: '#667eea'}}>
                      Specifically: {selectedTrend.specific_topic}
                    </p>
                  )}
                </div>
              )}
              
              <div className="detail-section">
                <h4>📝 Description</h4>
                <p>{selectedTrend.description || 'This topic is currently trending in your category'}</p>
              </div>
              
              <div className="detail-section">
                <h4>🎯 Why It's Trending</h4>
                <p>{selectedTrend.reason || 'High engagement and rapid growth in mentions across platforms'}</p>
              </div>
              
              <div className="detail-section">
                <h4>💡 Content Ideas</h4>
                <ul>
                  {(selectedTrend.content_ideas || [
                    'Create a tutorial or how-to guide',
                    'Share your unique perspective or hot take',
                    'Compare with related topics',
                    'Create a reaction or commentary video'
                  ]).map((idea, i) => (
                    <li key={i}>{idea}</li>
                  ))}
                </ul>
              </div>
              
              <div className="detail-section">
                <h4>📊 Trend Metrics</h4>
                <div className="metrics-grid">
                  <div className="metric-item">
                    <span className="metric-label">Category:</span>
                    <span className="metric-value">{selectedTrend.category || 'General'}</span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Engagement:</span>
                    <span className="metric-value">{selectedTrend.engagement_level || 'High'}</span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Velocity:</span>
                    <span className="metric-value">{selectedTrend.velocity || 'Rising'}</span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Longevity:</span>
                    <span className="metric-value">{selectedTrend.longevity || 'Medium'}</span>
                  </div>
                </div>
              </div>
              
              <div className="detail-section">
                <h4>⚡ Best Practices</h4>
                <ul>
                  <li>Act quickly - trends move fast</li>
                  <li>Add your unique perspective</li>
                  <li>Use relevant hashtags and keywords</li>
                  <li>Engage with your audience in comments</li>
                </ul>
              </div>
            </div>
            
            <div className="modal-actions">
              <button className="btn-primary btn-large">
                ✨ Generate Content from This Trend
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Trends
