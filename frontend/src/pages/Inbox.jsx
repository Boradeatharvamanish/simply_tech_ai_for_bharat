import { useState, useEffect } from 'react'
import { getOutreachEmails } from '../api'
import axios from 'axios'
import { API_BASE_URL } from '../config'

function Inbox({ user }) {
  const [emails, setEmails] = useState([])
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedEmail, setSelectedEmail] = useState(null)
  const [activeTab, setActiveTab] = useState('outreach') // 'outreach' or 'messages'
  const [showReplyModal, setShowReplyModal] = useState(false)
  const [replySubject, setReplySubject] = useState('')
  const [replyBody, setReplyBody] = useState('')
  const [sending, setSending] = useState(false)

  useEffect(() => {
    loadData()
  }, [user])

  const loadData = async () => {
    try {
      setLoading(true)
      const userId = user.user_id || user.id
      
      if (user.role === 'brand') {
        // Load outreach emails AND messages for brands
        try {
          const outreachResponse = await getOutreachEmails(userId)
          const outreachData = outreachResponse.data
          setEmails(Array.isArray(outreachData) ? outreachData : [])
        } catch (err) {
          console.error('Error loading outreach:', err)
          setEmails([])
        }
        
        // Also load messages (replies from creators)
        try {
          const messagesResponse = await axios.get(`${API_BASE_URL}/brands/${userId}/messages`)
          const messagesData = messagesResponse.data
          setMessages(Array.isArray(messagesData) ? messagesData : [])
        } catch (err) {
          console.error('Error loading messages:', err)
          setMessages([])
        }
      } else {
        // Load messages for creators
        const response = await axios.get(`${API_BASE_URL}/creators/${userId}/messages`)
        const data = response.data
        setMessages(Array.isArray(data) ? data : [])
      }
    } catch (error) {
      console.error('Error loading data:', error)
      setEmails([])
      setMessages([])
    } finally {
      setLoading(false)
    }
  }

  const handleReply = (message) => {
    setSelectedEmail(message)
    setReplySubject(`Re: ${message.subject}`)
    setReplyBody('')
    setShowReplyModal(true)
  }

  const handleReplyToOutreach = (email) => {
    // Store the outreach email for reply
    setSelectedEmail(email)
    setReplySubject(`Re: ${email.subject}`)
    setReplyBody('')
    setShowReplyModal(true)
  }

  const sendReply = async () => {
    if (!replySubject.trim() || !replyBody.trim()) {
      alert('Please fill in both subject and message')
      return
    }

    try {
      setSending(true)
      const userId = user.user_id || user.id
      const userRole = user.role
      
      // Check if replying to outreach email or message
      if (selectedEmail.outreach_id) {
        // Replying to outreach email - use /outreach/{outreach_id}/reply
        await axios.post(`${API_BASE_URL}/outreach/${selectedEmail.outreach_id}/reply`, {
          from_type: 'brand',
          from_id: userId,
          from_name: user.name || 'Brand',
          subject: replySubject,
          message: replyBody
        })
      } else if (userRole === 'brand') {
        // Brand replying to message
        await axios.post(`${API_BASE_URL}/messages/${selectedEmail.message_id}/reply`, {
          from_type: 'brand',
          from_id: userId,
          from_name: user.name || 'Brand',
          subject: replySubject,
          message: replyBody
        })
      } else {
        // Creator replying to brand
        await axios.post(`${API_BASE_URL}/messages/${selectedEmail.message_id}/reply`, {
          from_type: 'creator',
          from_id: userId,
          from_name: user.name || 'Creator',
          subject: replySubject,
          message: replyBody
        })
      }
      
      // Close modal and reset form first
      setShowReplyModal(false)
      setReplySubject('')
      setReplyBody('')
      setSelectedEmail(null)
      
      // Show success message
      alert('Reply sent successfully!')
      
      // Reload messages in background
      await loadData()
    } catch (error) {
      console.error('Error sending reply:', error)
      alert('Failed to send reply. Please try again.')
    } finally {
      setSending(false)
    }
  }

  const formatTimestamp = (timestamp) => {
    if (!timestamp) return 'Recently'
    const date = new Date(timestamp)
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const closeModal = () => {
    setSelectedEmail(null)
  }

  if (loading) {
    return <div className="loading">Loading inbox...</div>
  }

  // For creators, show messages from brands
  if (user.role === 'creator') {
    return (
      <div className="inbox-page">
        <div className="page-header">
          <h1>📧 Messages</h1>
          <p>Messages from brands about campaigns</p>
        </div>

        {messages.length === 0 ? (
          <div className="empty-state">
            <p>No messages yet</p>
          </div>
        ) : (
          <div className="inbox-container">
            <div className="emails-list">
              {messages.map((message) => (
                <div 
                  key={message.message_id}
                  className={`email-item ${selectedEmail?.message_id === message.message_id ? 'selected' : ''} ${message.read ? 'read' : 'unread'}`}
                  onClick={() => setSelectedEmail(message)}
                >
                  <div className="email-header">
                    <div className="email-from">
                      <div className="creator-avatar">
                        {message.from_name?.charAt(0) || '📧'}
                      </div>
                      <div className="email-info">
                        <h4>{message.from_name || 'Brand'}</h4>
                        <p className="email-campaign">{message.campaign_name || 'Campaign'}</p>
                      </div>
                    </div>
                    <span className="email-time">{formatTimestamp(message.timestamp || message.created_at)}</span>
                  </div>
                  
                  <div className="email-subject">
                    <strong>{message.subject}</strong>
                  </div>
                  
                  <div className="email-preview">
                    {message.message?.substring(0, 100)}...
                  </div>
                  
                  {!message.read && <div className="unread-dot"></div>}
                </div>
              ))}
            </div>

            {selectedEmail && (
              <div className="email-viewer">
                <div className="email-viewer-header">
                  <div className="email-viewer-from">
                    <div className="creator-avatar large">
                      {selectedEmail.from_name?.charAt(0) || '📧'}
                    </div>
                    <div>
                      <h3>{selectedEmail.from_name || 'Brand'}</h3>
                      <p className="email-campaign-name">
                        Re: {selectedEmail.campaign_name || 'Campaign'}
                      </p>
                    </div>
                  </div>
                  <span className="email-timestamp">
                    {formatTimestamp(selectedEmail.timestamp || selectedEmail.created_at)}
                  </span>
                </div>

                <div className="email-viewer-subject">
                  <h2>{selectedEmail.subject}</h2>
                </div>

                <div className="email-viewer-body">
                  <p>{selectedEmail.message}</p>
                </div>

                <div className="email-viewer-actions">
                  <button 
                    onClick={() => handleReply(selectedEmail)}
                    className="btn-primary"
                  >
                    💬 Reply
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {showReplyModal && (
          <div className="modal-overlay" onClick={() => setShowReplyModal(false)}>
            <div className="modal-content" onClick={(e) => e.stopPropagation()}>
              <button className="modal-close" onClick={() => setShowReplyModal(false)}>×</button>
              
              <h2>💬 Reply to {selectedEmail.from_name}</h2>
              <p className="modal-subtitle">Campaign: {selectedEmail.campaign_name}</p>
              
              <div className="email-editor">
                <div className="email-field">
                  <label>Subject:</label>
                  <input
                    type="text"
                    className="email-subject-input"
                    value={replySubject}
                    onChange={(e) => setReplySubject(e.target.value)}
                    placeholder="Enter subject"
                  />
                </div>
                
                <div className="email-field">
                  <label>Message:</label>
                  <textarea
                    className="email-body-textarea"
                    rows="10"
                    value={replyBody}
                    onChange={(e) => setReplyBody(e.target.value)}
                    placeholder="Write your reply..."
                  />
                </div>
                
                <div className="outreach-actions">
                  <button 
                    onClick={sendReply}
                    className="btn-primary"
                    disabled={sending}
                  >
                    {sending ? 'Sending...' : '📤 Send Reply'}
                  </button>
                  <button 
                    onClick={() => setShowReplyModal(false)}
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

  // For brands, show outreach emails and replies in tabs
  return (
    <div className="inbox-page">
      <div className="page-header">
        <h1>📧 Inbox</h1>
        <p>Messages from creators</p>
      </div>

      <div className="inbox-tabs">
        <button 
          className={`tab-btn ${activeTab === 'outreach' ? 'active' : ''}`}
          onClick={() => setActiveTab('outreach')}
        >
          📬 Outreach ({emails.length})
        </button>
        <button 
          className={`tab-btn ${activeTab === 'messages' ? 'active' : ''}`}
          onClick={() => setActiveTab('messages')}
        >
          💬 Replies ({messages.length})
        </button>
      </div>

      {activeTab === 'outreach' && emails.length === 0 && (
        <div className="empty-state">
          <p>No outreach emails yet</p>
        </div>
      )}

      {activeTab === 'messages' && messages.length === 0 && (
        <div className="empty-state">
          <p>No replies yet</p>
        </div>
      )}

      {((activeTab === 'outreach' && emails.length > 0) || (activeTab === 'messages' && messages.length > 0)) && (
        <div className="inbox-container">
          <div className="emails-list">
            {activeTab === 'outreach' && emails.map((email) => (
              <div 
                key={email.outreach_id || email.id}
                className={`email-item ${selectedEmail?.id === email.id ? 'selected' : ''} ${email.read ? 'read' : 'unread'}`}
                onClick={() => setSelectedEmail(email)}
              >
                <div className="email-header">
                  <div className="email-from">
                    <div className="creator-avatar">
                      {email.creator_name?.charAt(0) || '👤'}
                    </div>
                    <div className="email-info">
                      <h4>{email.creator_name || email.creator_id}</h4>
                      <p className="email-campaign">{email.campaign_name || 'Campaign'}</p>
                    </div>
                  </div>
                  <span className="email-time">{formatTimestamp(email.timestamp || email.created_at)}</span>
                </div>
                
                <div className="email-subject">
                  <strong>{email.subject}</strong>
                </div>
                
                <div className="email-preview">
                  {email.email_body?.substring(0, 100) || email.body?.substring(0, 100)}...
                </div>
                
                {!email.read && <div className="unread-dot"></div>}
              </div>
            ))}

            {activeTab === 'messages' && messages.map((message) => (
              <div 
                key={message.message_id}
                className={`email-item ${selectedEmail?.message_id === message.message_id ? 'selected' : ''} ${message.read ? 'read' : 'unread'}`}
                onClick={() => setSelectedEmail(message)}
              >
                <div className="email-header">
                  <div className="email-from">
                    <div className="creator-avatar">
                      {message.from_name?.charAt(0) || '📧'}
                    </div>
                    <div className="email-info">
                      <h4>{message.from_name || 'Creator'}</h4>
                      <p className="email-campaign">{message.campaign_name || 'Campaign'}</p>
                    </div>
                  </div>
                  <span className="email-time">{formatTimestamp(message.timestamp || message.created_at)}</span>
                </div>
                
                <div className="email-subject">
                  <strong>{message.subject}</strong>
                </div>
                
                <div className="email-preview">
                  {message.message?.substring(0, 100)}...
                </div>
                
                {!message.read && <div className="unread-dot"></div>}
              </div>
            ))}
          </div>

          {selectedEmail && (
            <div className="email-viewer">
              <div className="email-viewer-header">
                <div className="email-viewer-from">
                  <div className="creator-avatar large">
                    {(selectedEmail.creator_name?.charAt(0) || selectedEmail.from_name?.charAt(0) || '👤')}
                  </div>
                  <div>
                    <h3>{selectedEmail.creator_name || selectedEmail.from_name || selectedEmail.creator_id}</h3>
                    <p className="email-campaign-name">
                      Re: {selectedEmail.campaign_name || 'Campaign'}
                    </p>
                  </div>
                </div>
                <span className="email-timestamp">
                  {formatTimestamp(selectedEmail.timestamp || selectedEmail.created_at)}
                </span>
              </div>

              <div className="email-viewer-subject">
                <h2>{selectedEmail.subject}</h2>
              </div>

              <div className="email-viewer-body">
                <p>{selectedEmail.email_body || selectedEmail.message || selectedEmail.body}</p>
              </div>

              <div className="email-viewer-actions">
                {activeTab === 'outreach' && (
                  <button 
                    onClick={() => handleReplyToOutreach(selectedEmail)}
                    className="btn-primary"
                  >
                    💬 Reply
                  </button>
                )}
                {activeTab === 'messages' && (
                  <button 
                    onClick={() => handleReply(selectedEmail)}
                    className="btn-primary"
                  >
                    💬 Reply
                  </button>
                )}
              </div>

              {selectedEmail.match_score && (
                <div className="email-match-info">
                  <h4>🎯 Match Information</h4>
                  <div className="match-score-display">
                    <span className="score-label">Match Score:</span>
                    <span className="score-value">
                      {Math.round(selectedEmail.match_score * 100)}%
                    </span>
                  </div>
                  {selectedEmail.match_explanation && (
                    <p className="match-explanation">{selectedEmail.match_explanation}</p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {showReplyModal && (
        <div className="modal-overlay" onClick={() => setShowReplyModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setShowReplyModal(false)}>×</button>
            
            <h2>💬 Reply to {selectedEmail.from_name || selectedEmail.creator_name}</h2>
            <p className="modal-subtitle">Campaign: {selectedEmail.campaign_name}</p>
            
            <div className="email-editor">
              <div className="email-field">
                <label>Subject:</label>
                <input
                  type="text"
                  className="email-subject-input"
                  value={replySubject}
                  onChange={(e) => setReplySubject(e.target.value)}
                  placeholder="Enter subject"
                />
              </div>
              
              <div className="email-field">
                <label>Message:</label>
                <textarea
                  className="email-body-textarea"
                  rows="10"
                  value={replyBody}
                  onChange={(e) => setReplyBody(e.target.value)}
                  placeholder="Write your reply..."
                />
              </div>
              
              <div className="outreach-actions">
                <button 
                  onClick={sendReply}
                  className="btn-primary"
                  disabled={sending}
                >
                  {sending ? 'Sending...' : '📤 Send Reply'}
                </button>
                <button 
                  onClick={() => setShowReplyModal(false)}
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

export default Inbox
