import { useState, useEffect } from 'react'
import { getMatches, getMatchExplanation, generateOutreachEmail, sendOutreachEmail } from '../api'

function Matches({ user }) {
  const [matches, setMatches] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedMatch, setSelectedMatch] = useState(null)
  const [explanation, setExplanation] = useState(null)
  const [outreach, setOutreach] = useState(null)
  const [loadingExplanation, setLoadingExplanation] = useState(false)
  const [loadingOutreach, setLoadingOutreach] = useState(false)
  const [editableSubject, setEditableSubject] = useState('')
  const [editableBody, setEditableBody] = useState('')
  const [sendingEmail, setSendingEmail] = useState(false)

  useEffect(() => {
    loadMatches()
  }, [user])

  const loadMatches = async () => {
    try {
      setLoading(true)
      const userId = user.user_id || user.creator_id || user.id
      
      if (!userId) {
        console.error('No user ID found in user object:', user)
        setMatches([])
        setLoading(false)
        return
      }
      
      console.log('Loading matches for user ID:', userId)
      const response = await getMatches(userId)
      
      // Handle empty or invalid response gracefully
      if (!response || !response.data) {
        console.log('No matches data returned')
        setMatches([])
        setLoading(false)
        return
      }
      
      // Sort matches by match_score descending (highest first)
      const sortedMatches = (response.data || []).sort((a, b) => {
        const scoreA = parseFloat(a.match_score) || 0
        const scoreB = parseFloat(b.match_score) || 0
        return scoreB - scoreA
      })
      
      setMatches(sortedMatches)
    } catch (error) {
      console.error('Error loading matches:', error)
      
      // Only force logout on actual authentication errors (401/403)
      if (error.response && (error.response.status === 401 || error.response.status === 403)) {
        alert('⚠️ Session expired. Please login again.')
        localStorage.removeItem('user')
        localStorage.removeItem('token')
        window.location.href = '/'
      } else {
        // For other errors (404, 400, 500), just show empty state
        console.log('Unable to load matches, showing empty state')
        setMatches([])
      }
    } finally {
      setLoading(false)
    }
  }

  const handleViewExplanation = async (match) => {
    setSelectedMatch(match)
    setExplanation(null)
    setOutreach(null)
    setLoadingExplanation(true)
    
    try {
      const userId = user.user_id || user.creator_id || user.id
      const response = await getMatchExplanation(userId, match.campaign_id)
      setExplanation(response.data)
    } catch (error) {
      console.error('Error loading explanation:', error)
      setExplanation({ error: 'Failed to load explanation' })
    } finally {
      setLoadingExplanation(false)
    }
  }

  const handleGenerateOutreach = async () => {
    if (!selectedMatch) return
    
    setLoadingOutreach(true)
    try {
      const userId = user.user_id || user.creator_id || user.id
      const response = await generateOutreachEmail(userId, selectedMatch.campaign_id)
      setOutreach(response.data)
      // Set editable fields
      setEditableSubject(response.data.subject || '')
      setEditableBody(response.data.email_body || response.data.body || '')
    } catch (error) {
      console.error('Error generating outreach:', error)
      setOutreach({ error: 'Failed to generate outreach email' })
    } finally {
      setLoadingOutreach(false)
    }
  }

  const handleSendEmail = async () => {
    if (!selectedMatch || !editableSubject || !editableBody) return
    
    setSendingEmail(true)
    try {
      const userId = user.user_id || user.creator_id || user.id
      await sendOutreachEmail({
        creator_id: userId,
        campaign_id: selectedMatch.campaign_id,
        subject: editableSubject,
        email_body: editableBody
      })
      alert('✅ Outreach email sent successfully! The brand will see it in their inbox.')
      closeModal()
    } catch (error) {
      console.error('Error sending email:', error)
      alert('❌ Failed to send email. Please try again.')
    } finally {
      setSendingEmail(false)
    }
  }

  const handleCopyEmail = () => {
    if (editableSubject && editableBody) {
      navigator.clipboard.writeText(`Subject: ${editableSubject}\n\n${editableBody}`)
      alert('Email copied to clipboard!')
    }
  }

  const closeModal = () => {
    setSelectedMatch(null)
    setExplanation(null)
    setOutreach(null)
    setEditableSubject('')
    setEditableBody('')
  }

  if (loading) {
    return <div className="loading">Loading matches...</div>
  }

  return (
    <div className="matches-page">
      <div className="page-header">
        <h1>🎯 Your Campaign Matches</h1>
        <p>AI-powered matches based on your profile and content style</p>
      </div>

      {matches.length === 0 ? (
        <div className="empty-state">
          <p>No matches found. Check back later!</p>
        </div>
      ) : (
        <div className="matches-grid">
          {matches.map((match) => (
            <div key={match.campaign_id} className="match-card">
              <div className="match-header">
                <div>
                  <h3>{match.campaign_name || match.campaign_id}</h3>
                  {match.ai_powered && <span className="ai-badge">🤖 AI Matched</span>}
                </div>
                <div className="match-score">
                  <span className="score-value">{Math.round((match.match_score || 0) * 100)}%</span>
                  <span className="score-label">Match</span>
                </div>
              </div>
              
              <div className="match-details">
                <p><strong>Brand:</strong> {match.brand_name || 'Brand'}</p>
                <p><strong>Category:</strong> {match.category || match.campaign_category || 'General'}</p>
                <p><strong>Budget:</strong> ${(match.campaign_budget || match.budget || 0).toLocaleString()}</p>
                {match.campaign_description && (
                  <p className="match-description">{match.campaign_description.substring(0, 100)}...</p>
                )}
              </div>
              
              <div className="match-actions">
                <button 
                  onClick={() => handleViewExplanation(match)}
                  className="btn-primary"
                >
                  🤖 Why This Match?
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedMatch && (
        <div className="modal-overlay" onClick={closeModal}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={closeModal}>×</button>
            
            <h2>🎯 Match Analysis</h2>
            <h3>{selectedMatch.campaign_name || selectedMatch.campaign_id}</h3>
            
            {loadingExplanation ? (
              <div className="loading">Generating AI explanation...</div>
            ) : explanation ? (
              <div className="explanation-section">
                {explanation.error ? (
                  <p className="error">{explanation.error}</p>
                ) : (
                  <>
                    <div className="explanation-text">
                      <h4>🤖 AI Analysis</h4>
                      <p>{explanation.explanation || explanation.match_explanation}</p>
                    </div>
                    
                    {explanation.key_strengths && explanation.key_strengths.length > 0 && (
                      <div className="key-strengths">
                        <h4>💪 Key Strengths</h4>
                        <ul>
                          {explanation.key_strengths.map((strength, idx) => (
                            <li key={idx}>{strength}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    
                    <div className="match-breakdown">
                      <h4>Match Score Breakdown</h4>
                      <div className="score-bars">
                        <div className="score-bar">
                          <span>Content Alignment</span>
                          <div className="bar">
                            <div className="bar-fill" style={{ width: `${(explanation.content_score || 0.8) * 100}%` }}></div>
                          </div>
                          <span>{Math.round((explanation.content_score || 0.8) * 100)}%</span>
                        </div>
                        <div className="score-bar">
                          <span>Audience Match</span>
                          <div className="bar">
                            <div className="bar-fill" style={{ width: `${(explanation.audience_score || 0.75) * 100}%` }}></div>
                          </div>
                          <span>{Math.round((explanation.audience_score || 0.75) * 100)}%</span>
                        </div>
                        <div className="score-bar">
                          <span>Performance Potential</span>
                          <div className="bar">
                            <div className="bar-fill" style={{ width: `${(explanation.performance_score || 0.85) * 100}%` }}></div>
                          </div>
                          <span>{Math.round((explanation.performance_score || 0.85) * 100)}%</span>
                        </div>
                      </div>
                    </div>
                    
                    {explanation.recommendations && explanation.recommendations.length > 0 && (
                      <div className="recommendations">
                        <h4>💡 Content Recommendations</h4>
                        <ul>
                          {explanation.recommendations.map((rec, idx) => (
                            <li key={idx}>{rec}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    
                    {!outreach && (
                      <button 
                        onClick={handleGenerateOutreach}
                        className="btn-primary btn-large"
                        disabled={loadingOutreach}
                      >
                        {loadingOutreach ? '✨ Generating...' : '✨ Generate Outreach Email'}
                      </button>
                    )}
                  </>
                )}
              </div>
            ) : null}
            
            {outreach && (
              <div className="outreach-section">
                <h4>📧 Outreach Email (Editable)</h4>
                {outreach.error ? (
                  <p className="error">{outreach.error}</p>
                ) : (
                  <>
                    <div className="email-editor">
                      <div className="email-field">
                        <label><strong>Subject:</strong></label>
                        <input
                          type="text"
                          value={editableSubject}
                          onChange={(e) => setEditableSubject(e.target.value)}
                          className="email-subject-input"
                          placeholder="Email subject"
                        />
                      </div>
                      <div className="email-field">
                        <label><strong>Body:</strong></label>
                        <textarea
                          value={editableBody}
                          onChange={(e) => setEditableBody(e.target.value)}
                          className="email-body-textarea"
                          rows="10"
                          placeholder="Email body"
                        />
                      </div>
                    </div>
                    <div className="outreach-actions">
                      <button onClick={handleCopyEmail} className="btn-secondary">
                        📋 Copy to Clipboard
                      </button>
                      <button 
                        onClick={handleSendEmail} 
                        className="btn-primary"
                        disabled={sendingEmail || !editableSubject || !editableBody}
                      >
                        {sendingEmail ? '📤 Sending...' : '📤 Send to Brand'}
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default Matches
