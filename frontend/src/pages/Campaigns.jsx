import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { getCampaigns } from '../api'

function Campaigns({ user }) {
  const navigate = useNavigate()
  const [campaigns, setCampaigns] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedCampaign, setSelectedCampaign] = useState(null)

  useEffect(() => {
    loadCampaigns()
  }, [])

  const loadCampaigns = async () => {
    try {
      setLoading(true)
      const response = await getCampaigns()
      // Filter campaigns to show only those created by this brand
      const allCampaigns = response.data || []
      const myCampaigns = allCampaigns.filter(c => c.brand_id === user.user_id || c.brand_id === user.creator_id)
      setCampaigns(myCampaigns)
    } catch (error) {
      console.error('Error loading campaigns:', error)
      setCampaigns([])
    } finally {
      setLoading(false)
    }
  }

  const closeModal = () => {
    setSelectedCampaign(null)
  }

  if (loading) {
    return <div className="loading">Loading campaigns...</div>
  }

  return (
    <div className="campaigns-page">
      <div className="page-header">
        <div>
          <h1>📢 My Campaigns</h1>
          <p>Manage your active marketing campaigns</p>
        </div>
        <button 
          onClick={() => navigate('/create-campaign')}
          className="btn-primary"
        >
          ➕ Create Campaign
        </button>
      </div>

      {campaigns.length === 0 ? (
        <div className="empty-state">
          <p>No campaigns found</p>
        </div>
      ) : (
        <div className="campaigns-grid">
          {campaigns.map((campaign) => (
            <div key={campaign.campaign_id} className="campaign-card">
              <div className="campaign-header">
                <h3>{campaign.campaign_name || campaign.campaign_id}</h3>
                <span className={`status-badge ${campaign.status || 'active'}`}>
                  {campaign.status || 'Active'}
                </span>
              </div>
              
              <div className="campaign-details">
                <p className="campaign-description">
                  {campaign.description || 'No description available'}
                </p>
                
                <div className="campaign-meta">
                  <div className="meta-item">
                    <span className="meta-label">Category:</span>
                    <span className="meta-value">{campaign.category || 'General'}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-label">Budget:</span>
                    <span className="meta-value">${(campaign.budget || 0).toLocaleString()}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-label">Target Audience:</span>
                    <span className="meta-value">{campaign.target_audience || 'General'}</span>
                  </div>
                </div>
              </div>
              
              <div className="campaign-stats">
                <div className="stat">
                  <span className="stat-value">{campaign.matched_creators || 0}</span>
                  <span className="stat-label">Matched Creators</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{campaign.active_assignments || 0}</span>
                  <span className="stat-label">Active Assignments</span>
                </div>
                <div className="stat">
                  <span className="stat-value">{campaign.completed_content || 0}</span>
                  <span className="stat-label">Completed</span>
                </div>
              </div>
              
              <div className="campaign-actions">
                <button 
                  onClick={() => setSelectedCampaign(campaign)}
                  className="btn-primary"
                >
                  View Details
                </button>
                <button className="btn-secondary">
                  View Creators
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedCampaign && (
        <div className="modal-overlay" onClick={closeModal}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={closeModal}>×</button>
            
            <h2>📢 Campaign Details</h2>
            <h3>{selectedCampaign.campaign_name}</h3>
            
            <div className="campaign-full-details">
              <div className="detail-section">
                <h4>Description</h4>
                <p>{selectedCampaign.description || 'No description available'}</p>
              </div>
              
              <div className="detail-section">
                <h4>Campaign Goals</h4>
                <p>{selectedCampaign.goals || 'Increase brand awareness and drive engagement with target audience'}</p>
              </div>
              
              <div className="detail-section">
                <h4>Target Audience</h4>
                <p>{selectedCampaign.target_audience || 'General audience'}</p>
              </div>
              
              <div className="detail-section">
                <h4>Key Messages</h4>
                <ul>
                  {(selectedCampaign.key_messages || [
                    'Authentic brand storytelling',
                    'Product benefits and features',
                    'Call to action for engagement'
                  ]).map((message, i) => (
                    <li key={i}>{message}</li>
                  ))}
                </ul>
              </div>
              
              <div className="detail-section">
                <h4>Budget & Timeline</h4>
                <p><strong>Total Budget:</strong> ${(selectedCampaign.budget || 0).toLocaleString()}</p>
                <p><strong>Start Date:</strong> {selectedCampaign.start_date || 'TBD'}</p>
                <p><strong>End Date:</strong> {selectedCampaign.end_date || 'TBD'}</p>
              </div>
            </div>
            
            <div className="modal-actions">
              <button className="btn-primary">
                📋 Create Assignment
              </button>
              <button className="btn-secondary">
                👥 View Matched Creators
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Campaigns
