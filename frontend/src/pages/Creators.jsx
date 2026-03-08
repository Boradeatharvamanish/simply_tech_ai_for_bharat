import { useState, useEffect } from 'react'
import { getMatchedCreators, sendBrandMessage } from '../api'
import { useNavigate } from 'react-router-dom'

function Creators({ user }) {
  const [creators, setCreators] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedCreator, setSelectedCreator] = useState(null)
  const [showEmailModal, setShowEmailModal] = useState(false)
  const [emailCreator, setEmailCreator] = useState(null)
  const [emailSubject, setEmailSubject] = useState('')
  const [emailBody, setEmailBody] = useState('')
  const [sending, setSending] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    loadCreators()
  }, [user])

  const loadCreators = async () => {
    try {
      setLoading(true)
      const userId = user.user_id || user.id
      const response = await getMatchedCreators(userId)
      setCreators(response.data || [])
    } catch (error) {
      console.error('Error loading creators:', error)
      setCreators([])
    } finally {
      setLoading(false)
    }
  }

  const handleViewDetails = (creator) => {
    setSelectedCreator(creator)
  }

  const handleSendEmail = (creator) => {
    setEmailCreator(creator)
    setEmailSubject(`Re: ${creator.campaign_name} Campaign`)
    setEmailBody('')
    setShowEmailModal(true)
  }

  const handleViewProfile = (creator) => {
    // Navigate to creator profile or show profile details
    navigate(`/creator-profile/${creator.creator_id}`)
  }

  const sendEmail = async () => {
    if (!emailSubject.trim() || !emailBody.trim()) {
      alert('Please fill in both subject and message')
      return
    }

    try {
      setSending(true)
      const userId = user.user_id || user.id
      await sendBrandMessage({
        brand_id: userId,
        brand_name: user.name || 'Brand',
        creator_id: emailCreator.creator_id,
        creator_name: emailCreator.name,
        campaign_id: emailCreator.campaign_id,
        campaign_name: emailCreator.campaign_name,
        subject: emailSubject,
        message: emailBody
      })
      
      alert('Email sent successfully!')
      setShowEmailModal(false)
      setEmailSubject('')
      setEmailBody('')
      setEmailCreator(null)
    } catch (error) {
      console.error('Error sending email:', error)
      alert('Failed to send email. Please try again.')
    } finally {
      setSending(false)
    }
  }

  const closeModal = () => {
    setSelectedCreator(null)
  }

  const formatDate = (timestamp) => {
    if (!timestamp) return 'Recently'
    const date = new Date(timestamp)
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric',
      year: 'numeric'
    })
  }

  if (loading) {
    return <div className="loading">Loading matched creators...</div>
  }

  return (
    <div className="creators-page">
      <div className="page-header">
        <h1>👥 Matched Creators</h1>
        <p>Creators who applied to your campaigns with AI match scores</p>
      </div>

      {creators.length === 0 ? (
        <div className="empty-state">
          <p>No creators have applied to your campaigns yet</p>
        </div>
      ) : (
        <div className="creators-grid">
          {creators.map((creator) => (
            <div key={`${creator.creator_id}_${creator.campaign_id}`} className="creator-card">
              <div className="creator-header">
                <div className="creator-avatar">
                  {creator.profile_photo ? (
                    <img src={creator.profile_photo} alt={creator.name} />
                  ) : (
                    creator.name?.charAt(0) || '👤'
                  )}
                </div>
                <div className="creator-info">
                  <h3>{creator.name || creator.creator_id}</h3>
                  <p className="creator-category">{creator.niche || 'Content Creator'}</p>
                </div>
              </div>
              
              <div className="campaign-tag">
                📋 {creator.campaign_name}
              </div>
              
              <div className="creator-stats">
                <div className="stat">
                  <span className="stat-value">{(creator.instagram_followers || creator.followers || 0).toLocaleString()}</span>
                  <span className="stat-label">Followers</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{(creator.engagement_rate || 0).toFixed(1)}%</span>
                  <span className="stat-label">Engagement</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{creator.platform || 'Instagram'}</span>
                  <span className="stat-label">Platform</span>
                </div>
              </div>
              
              <div className="match-score-badge">
                🎯 {Math.round(creator.match_score * 100)}% AI Match
              </div>
              
              <div className="applied-date">
                Applied: {formatDate(creator.applied_at)}
              </div>
              
              <div className="creator-actions">
                <button 
                  onClick={() => handleViewDetails(creator)}
                  className="btn-primary"
                >
                  🤖 View AI Analysis
                </button>
                <button 
                  onClick={() => handleSendEmail(creator)}
                  className="btn-secondary"
                >
                  📧 Send Email
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedCreator && (
        <div className="modal-overlay" onClick={closeModal}>
          <div className="modal-content large" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={closeModal}>×</button>
            
            <h2>🤖 AI Match Analysis</h2>
            <h3>{selectedCreator.name || selectedCreator.creator_id}</h3>
            <p className="modal-subtitle">Applied for: {selectedCreator.campaign_name}</p>
            
            <div className="analysis-section">
              <div className="match-score-display-large">
                <div className="score-circle">
                  <span className="score-number">{Math.round(selectedCreator.match_score * 100)}%</span>
                  <span className="score-label">Overall Match</span>
                </div>
              </div>
              
              <div className="analysis-summary">
                <div className="summary-card">
                  <h4>📝 Content Alignment</h4>
                  <p className="score-value">{Math.round((selectedCreator.content_score || 0.85) * 100)}%</p>
                  <p className="score-description">Content style and quality fit</p>
                </div>
                <div className="summary-card">
                  <h4>👥 Audience Fit</h4>
                  <p className="score-value">{Math.round((selectedCreator.audience_score || 0.78) * 100)}%</p>
                  <p className="score-description">Target audience alignment</p>
                </div>
                <div className="summary-card">
                  <h4>📊 Performance Potential</h4>
                  <p className="score-value">{Math.round((selectedCreator.performance_score || 0.82) * 100)}%</p>
                  <p className="score-description">Expected campaign success</p>
                </div>
              </div>
              
              <div className="ai-explanation-section">
                <h4>🤖 AI Analysis</h4>
                <p className="ai-explanation-text">{selectedCreator.ai_explanation}</p>
              </div>
              
              <div className="creator-details-section">
                <h4>📊 Creator Stats</h4>
                <div className="stats-grid">
                  <div className="stat-item">
                    <span className="stat-label">Instagram Followers:</span>
                    <span className="stat-value">{(selectedCreator.instagram_followers || 0).toLocaleString()}</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-label">YouTube Subscribers:</span>
                    <span className="stat-value">{(selectedCreator.youtube_subscribers || 0).toLocaleString()}</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-label">Engagement Rate:</span>
                    <span className="stat-value">{(selectedCreator.engagement_rate || 0).toFixed(1)}%</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-label">Niche:</span>
                    <span className="stat-value">{selectedCreator.niche || 'General'}</span>
                  </div>
                </div>
                
                {selectedCreator.bio && (
                  <div className="creator-bio">
                    <h5>Bio:</h5>
                    <p>{selectedCreator.bio}</p>
                  </div>
                )}
              </div>
              
              <div className="analysis-actions">
                <button 
                  onClick={() => navigate('/create-assignment', { 
                    state: { 
                      creatorId: selectedCreator.creator_id,
                      campaignId: selectedCreator.campaign_id,
                      creatorName: selectedCreator.name,
                      campaignName: selectedCreator.campaign_name
                    } 
                  })}
                  className="btn-primary btn-large"
                >
                  📋 Create Assignment
                </button>
                <button 
                  onClick={() => handleViewProfile(selectedCreator)}
                  className="btn-secondary"
                >
                  👤 View Full Profile
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {showEmailModal && emailCreator && (
        <div className="modal-overlay" onClick={() => setShowEmailModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setShowEmailModal(false)}>×</button>
            
            <h2>📧 Send Email to {emailCreator.name}</h2>
            <p className="modal-subtitle">Campaign: {emailCreator.campaign_name}</p>
            
            <div className="email-editor">
              <div className="email-field">
                <label>Subject:</label>
                <input
                  type="text"
                  className="email-subject-input"
                  value={emailSubject}
                  onChange={(e) => setEmailSubject(e.target.value)}
                  placeholder="Enter email subject"
                />
              </div>
              
              <div className="email-field">
                <label>Message:</label>
                <textarea
                  className="email-body-textarea"
                  rows="10"
                  value={emailBody}
                  onChange={(e) => setEmailBody(e.target.value)}
                  placeholder="Write your message to the creator..."
                />
              </div>
              
              <div className="outreach-actions">
                <button 
                  onClick={sendEmail}
                  className="btn-primary"
                  disabled={sending}
                >
                  {sending ? 'Sending...' : '📤 Send Email'}
                </button>
                <button 
                  onClick={() => setShowEmailModal(false)}
                  className="btn-secondary"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Creators
