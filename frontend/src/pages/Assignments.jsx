import { useState, useEffect } from 'react'
import { getAssignments, updateAssignmentStatus, generateContentFromAssignment, getAssignmentComments, addAssignmentComment, reviewAssignment } from '../api'
import { useNavigate } from 'react-router-dom'

function Assignments({ user }) {
  const [assignments, setAssignments] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedAssignment, setSelectedAssignment] = useState(null)
  const [comments, setComments] = useState([])
  const [newComment, setNewComment] = useState('')
  const [reviewFeedback, setReviewFeedback] = useState('')
  const [deliverablesLink, setDeliverablesLink] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    loadAssignments()
  }, [user])

  useEffect(() => {
    if (selectedAssignment) {
      loadComments(selectedAssignment.assignment_id)
    }
  }, [selectedAssignment])

  const loadAssignments = async () => {
    try {
      setLoading(true)
      const response = await getAssignments(user.user_id, user.role)
      setAssignments(response.data || [])
    } catch (error) {
      console.error('Error loading assignments:', error)
      setAssignments([])
    } finally {
      setLoading(false)
    }
  }

  const loadComments = async (assignmentId) => {
    try {
      const response = await getAssignmentComments(assignmentId)
      setComments(response.data || [])
    } catch (error) {
      console.error('Error loading comments:', error)
      setComments([])
    }
  }

  const handleStatusUpdate = async (assignmentId, newStatus, additionalData = {}) => {
    try {
      await updateAssignmentStatus(assignmentId, newStatus, additionalData)
      await loadAssignments()
      if (selectedAssignment && selectedAssignment.assignment_id === assignmentId) {
        const updated = assignments.find(a => a.assignment_id === assignmentId)
        if (updated) {
          setSelectedAssignment({ ...updated, status: newStatus, ...additionalData })
        }
      }
      alert('Assignment status updated successfully!')
      if (newStatus === 'submitted') {
        setDeliverablesLink('') // Clear the input after submission
      }
    } catch (error) {
      console.error('Error updating status:', error)
      alert('Failed to update assignment status')
    }
  }

  const handleAddComment = async () => {
    if (!newComment.trim()) return
    
    try {
      setSubmitting(true)
      await addAssignmentComment(selectedAssignment.assignment_id, {
        user_id: user.user_id,
        user_name: user.name || user.brand_name || 'User',
        user_type: user.role,
        comment: newComment
      })
      setNewComment('')
      await loadComments(selectedAssignment.assignment_id)
      alert('Comment added successfully!')
    } catch (error) {
      console.error('Error adding comment:', error)
      alert('Failed to add comment')
    } finally {
      setSubmitting(false)
    }
  }

  const handleReviewAssignment = async (approved) => {
    try {
      setSubmitting(true)
      await reviewAssignment(selectedAssignment.assignment_id, {
        approved,
        feedback: reviewFeedback
      })
      setReviewFeedback('')
      await loadAssignments()
      setSelectedAssignment(null)
      alert(approved ? 'Assignment approved!' : 'Revision requested')
    } catch (error) {
      console.error('Error reviewing assignment:', error)
      alert('Failed to review assignment')
    } finally {
      setSubmitting(false)
    }
  }

  const handleGenerateContent = (assignmentId) => {
    navigate('/generate-content', { state: { assignmentId } })
  }

  const getStatusColor = (status) => {
    const colors = {
      pending: '#f59e0b',
      accepted: '#3b82f6',
      in_progress: '#8b5cf6',
      submitted: '#10b981',
      completed: '#059669',
      rejected: '#ef4444'
    }
    return colors[status] || '#6b7280'
  }

  const getStatusLabel = (status) => {
    const labels = {
      pending: 'Pending',
      accepted: 'Accepted',
      in_progress: 'In Progress',
      submitted: 'Submitted',
      completed: 'Completed',
      rejected: 'Rejected'
    }
    return labels[status] || status
  }

  const closeModal = () => {
    setSelectedAssignment(null)
  }

  if (loading) {
    return <div className="loading">Loading assignments...</div>
  }

  return (
    <div className="assignments-page">
      <div className="page-header">
        <h1>📋 {user.role === 'creator' ? 'My Assignments' : 'Created Assignments'}</h1>
        <p>{user.role === 'creator' ? 'Manage your brand assignments' : 'Track assignments sent to creators'}</p>
      </div>

      {assignments.length === 0 ? (
        <div className="empty-state">
          <p>No assignments found</p>
        </div>
      ) : (
        <div className="assignments-grid">
          {assignments.map((assignment) => (
            <div key={assignment.assignment_id} className="assignment-card">
              <div className="assignment-header">
                <h3>{assignment.campaign_name || 'Assignment'}</h3>
                <span 
                  className="status-badge" 
                  style={{ background: getStatusColor(assignment.status) }}
                >
                  {getStatusLabel(assignment.status)}
                </span>
              </div>
              
              <div className="assignment-details">
                <p className="assignment-brief">{assignment.brief}</p>
                
                <div className="assignment-meta">
                  <div className="meta-item">
                    <span className="meta-icon">📅</span>
                    <span>Deadline: {assignment.deadline || 'TBD'}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-icon">💰</span>
                    <span>Budget: ${(assignment.budget || 0).toLocaleString()}</span>
                  </div>
                  {user.role === 'brand' && (
                    <div className="meta-item">
                      <span className="meta-icon">👤</span>
                      <span>Creator: {assignment.creator_name || assignment.creator_id}</span>
                    </div>
                  )}
                </div>
              </div>
              
              <div className="assignment-actions">
                <button 
                  onClick={() => setSelectedAssignment(assignment)}
                  className="btn-primary"
                >
                  View Details
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedAssignment && (
        <div className="modal-overlay" onClick={closeModal}>
          <div className="modal-content large" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={closeModal}>×</button>
            
            <h2>📋 Assignment Details</h2>
            <h3>{selectedAssignment.campaign_name}</h3>
            
            <div className="assignment-status-header">
              <span 
                className="status-badge large" 
                style={{ background: getStatusColor(selectedAssignment.status) }}
              >
                {getStatusLabel(selectedAssignment.status)}
              </span>
            </div>
            
            <div className="assignment-full-details">
              <div className="detail-section">
                <h4>📝 Brief</h4>
                <p>{selectedAssignment.brief}</p>
              </div>
              
              <div className="detail-section">
                <h4>📦 Deliverables</h4>
                <p>{selectedAssignment.deliverables || 'Not specified'}</p>
                {selectedAssignment.deliverables_link && (
                  <div className="deliverables-link-display">
                    <strong>📎 Submitted Work:</strong>
                    <a href={selectedAssignment.deliverables_link} target="_blank" rel="noopener noreferrer" className="deliverables-link">
                      {selectedAssignment.deliverables_link}
                    </a>
                  </div>
                )}
              </div>
              
              <div className="detail-section">
                <h4>📊 Assignment Info</h4>
                <div className="info-grid">
                  <div className="info-item">
                    <strong>Deadline:</strong>
                    <span>{selectedAssignment.deadline || 'TBD'}</span>
                  </div>
                  <div className="info-item">
                    <strong>Budget:</strong>
                    <span>${(selectedAssignment.budget || 0).toLocaleString()}</span>
                  </div>
                  {user.role === 'brand' && (
                    <div className="info-item">
                      <strong>Creator:</strong>
                      <span>{selectedAssignment.creator_name || selectedAssignment.creator_id}</span>
                    </div>
                  )}
                  {user.role === 'creator' && (
                    <div className="info-item">
                      <strong>Brand:</strong>
                      <span>{selectedAssignment.brand_name || selectedAssignment.brand_id}</span>
                    </div>
                  )}
                </div>
              </div>
              
              <div className="detail-section">
                <h4>💬 Comments & Feedback</h4>
                <div className="comments-list">
                  {comments.length === 0 ? (
                    <p className="no-comments">No comments yet</p>
                  ) : (
                    comments.map((comment) => (
                      <div key={comment.comment_id} className="comment-item">
                        <div className="comment-header">
                          <strong>{comment.user_name}</strong>
                          <span className="comment-type">({comment.user_type})</span>
                          <span className="comment-time">{new Date(comment.created_at).toLocaleString()}</span>
                        </div>
                        <p className="comment-text">{comment.comment}</p>
                      </div>
                    ))
                  )}
                </div>
                
                <div className="add-comment">
                  <textarea
                    value={newComment}
                    onChange={(e) => setNewComment(e.target.value)}
                    placeholder="Add a comment or feedback..."
                    rows={3}
                  />
                  <button 
                    onClick={handleAddComment}
                    disabled={!newComment.trim() || submitting}
                    className="btn-secondary"
                  >
                    {submitting ? 'Adding...' : '💬 Add Comment'}
                  </button>
                </div>
              </div>
            </div>
            
            {user.role === 'creator' && (
              <div className="assignment-creator-actions">
                {selectedAssignment.status === 'pending' && (
                  <>
                    <button 
                      onClick={() => handleStatusUpdate(selectedAssignment.assignment_id, 'accepted')}
                      className="btn-primary"
                    >
                      ✅ Accept Assignment
                    </button>
                    <button 
                      onClick={() => handleStatusUpdate(selectedAssignment.assignment_id, 'rejected')}
                      className="btn-secondary"
                    >
                      ❌ Reject
                    </button>
                  </>
                )}
                
                {selectedAssignment.status === 'accepted' && (
                  <>
                    <button 
                      onClick={() => handleGenerateContent(selectedAssignment.assignment_id)}
                      className="btn-primary"
                    >
                      ✨ Generate Content
                    </button>
                    <button 
                      onClick={() => handleStatusUpdate(selectedAssignment.assignment_id, 'in_progress')}
                      className="btn-secondary"
                    >
                      🚀 Start Working
                    </button>
                  </>
                )}
                
                {selectedAssignment.status === 'in_progress' && (
                  <div className="submit-work-section">
                    <h4>📤 Submit Your Work</h4>
                    <input
                      type="url"
                      value={deliverablesLink}
                      onChange={(e) => setDeliverablesLink(e.target.value)}
                      placeholder="Enter link to your deliverables (Google Drive, Dropbox, etc.)"
                      className="deliverables-input"
                    />
                    <button 
                      onClick={() => handleStatusUpdate(selectedAssignment.assignment_id, 'submitted', { deliverables_link: deliverablesLink })}
                      disabled={!deliverablesLink.trim()}
                      className="btn-primary btn-large"
                    >
                      📤 Submit Work
                    </button>
                  </div>
                )}
              </div>
            )}
            
            {user.role === 'brand' && selectedAssignment.status === 'submitted' && (
              <div className="assignment-brand-actions">
                <div className="review-section">
                  <textarea
                    value={reviewFeedback}
                    onChange={(e) => setReviewFeedback(e.target.value)}
                    placeholder="Add review feedback (optional)..."
                    rows={3}
                  />
                </div>
                <div className="review-buttons">
                  <button 
                    onClick={() => handleReviewAssignment(true)}
                    disabled={submitting}
                    className="btn-primary"
                  >
                    {submitting ? 'Processing...' : '✅ Approve & Complete'}
                  </button>
                  <button 
                    onClick={() => handleReviewAssignment(false)}
                    disabled={submitting}
                    className="btn-secondary"
                  >
                    {submitting ? 'Processing...' : '🔄 Request Revisions'}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default Assignments
