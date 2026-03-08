import { useState, useEffect } from 'react'
import { createAssignment } from '../api'

function CreateAssignment({ user }) {
  const [campaigns, setCampaigns] = useState([])
  const [creators, setCreators] = useState([])
  const [selectedCampaign, setSelectedCampaign] = useState('')
  const [formData, setFormData] = useState({
    campaign_id: '',
    creator_id: '',
    brief: '',
    deliverables: '',
    deadline: '',
    budget: ''
  })
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    loadCampaigns()
  }, [user])

  useEffect(() => {
    if (selectedCampaign) {
      loadCreatorsForCampaign(selectedCampaign)
    } else {
      setCreators([])
    }
  }, [selectedCampaign])

  const loadCampaigns = async () => {
    try {
      // Fetch only campaigns created by this brand
      const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'https://hz55kwddbj.execute-api.ap-south-1.amazonaws.com/prod'}/campaigns`)
      const allCampaigns = await response.json()
      
      // Filter to only this brand's ongoing campaigns
      const brandCampaigns = allCampaigns.filter(c => 
        c.brand_id === user.user_id && 
        c.status === 'active'
      )
      setCampaigns(brandCampaigns)
    } catch (error) {
      console.error('Error loading campaigns:', error)
    }
  }

  const loadCreatorsForCampaign = async (campaignId) => {
    try {
      // Fetch creators who sent outreach for this campaign
      const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'https://hz55kwddbj.execute-api.ap-south-1.amazonaws.com/prod'}/campaigns/${campaignId}/interested-creators`)
      const interestedCreators = await response.json()
      setCreators(interestedCreators)
    } catch (error) {
      console.error('Error loading creators:', error)
      setCreators([])
    }
  }

  const handleChange = (e) => {
    const { name, value } = e.target
    
    if (name === 'campaign_id') {
      setSelectedCampaign(value)
      setFormData(prev => ({ ...prev, campaign_id: value, creator_id: '' }))
    } else {
      setFormData(prev => ({ ...prev, [name]: value }))
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError(null)
    setSuccess(false)
    
    try {
      await createAssignment({
        ...formData,
        brand_id: user.user_id,
        status: 'pending'
      })
      setSuccess(true)
      setFormData({
        campaign_id: '',
        creator_id: '',
        brief: '',
        deliverables: '',
        deadline: '',
        budget: ''
      })
      setSelectedCampaign('')
    } catch (error) {
      console.error('Error creating assignment:', error)
      setError('Failed to create assignment. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="create-assignment-page">
      <div className="page-header">
        <h1>📋 Create Assignment</h1>
        <p>Send a new assignment to a creator</p>
      </div>

      {success && (
        <div className="success-message">
          ✅ Assignment created successfully! The creator will be notified.
        </div>
      )}

      {error && (
        <div className="error-message">
          ❌ {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="assignment-form">
        <div className="form-group">
          <label htmlFor="campaign_id">Campaign *</label>
          <select
            id="campaign_id"
            name="campaign_id"
            value={formData.campaign_id}
            onChange={handleChange}
            required
          >
            <option value="">Select a campaign</option>
            {campaigns.map(campaign => (
              <option key={campaign.campaign_id} value={campaign.campaign_id}>
                {campaign.campaign_name || campaign.campaign_id}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="creator_id">Creator *</label>
          <select
            id="creator_id"
            name="creator_id"
            value={formData.creator_id}
            onChange={handleChange}
            required
          >
            <option value="">Select a creator</option>
            {creators.map(creator => (
              <option key={creator.creator_id} value={creator.creator_id}>
                {creator.name || creator.creator_id}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="brief">Assignment Brief *</label>
          <textarea
            id="brief"
            name="brief"
            value={formData.brief}
            onChange={handleChange}
            placeholder="Describe what you want the creator to produce..."
            rows={6}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="deliverables">Deliverables *</label>
          <textarea
            id="deliverables"
            name="deliverables"
            value={formData.deliverables}
            onChange={handleChange}
            placeholder="List the expected deliverables (e.g., 1 YouTube video, 3 Instagram posts)"
            rows={4}
            required
          />
        </div>

        <div className="form-row">
          <div className="form-group">
            <label htmlFor="deadline">Deadline *</label>
            <input
              type="date"
              id="deadline"
              name="deadline"
              value={formData.deadline}
              onChange={handleChange}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="budget">Budget ($) *</label>
            <input
              type="number"
              id="budget"
              name="budget"
              value={formData.budget}
              onChange={handleChange}
              placeholder="5000"
              min="0"
              required
            />
          </div>
        </div>

        <button 
          type="submit" 
          className="btn-primary btn-large"
          disabled={submitting}
        >
          {submitting ? '📤 Creating...' : '📤 Create Assignment'}
        </button>
      </form>

      <div className="assignment-preview">
        <h3>Preview</h3>
        <div className="preview-content">
          <p><strong>Campaign:</strong> {formData.campaign_id || 'Not selected'}</p>
          <p><strong>Creator:</strong> {formData.creator_id || 'Not selected'}</p>
          <p><strong>Brief:</strong> {formData.brief || 'No brief provided'}</p>
          <p><strong>Deliverables:</strong> {formData.deliverables || 'No deliverables specified'}</p>
          <p><strong>Deadline:</strong> {formData.deadline || 'No deadline set'}</p>
          <p><strong>Budget:</strong> ${formData.budget || '0'}</p>
        </div>
      </div>
    </div>
  )
}

export default CreateAssignment
