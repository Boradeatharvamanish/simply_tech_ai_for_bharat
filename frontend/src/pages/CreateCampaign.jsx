import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { createCampaign } from '../api'

function CreateCampaign({ user }) {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [formData, setFormData] = useState({
    campaign_name: '',
    description: '',
    objective: 'Brand Awareness',
    category: 'Tech/Gadgets',
    target_audience: '',
    budget: '',
    target_niches: [],
    content_requirements: '',
    start_date: '',
    end_date: ''
  })

  const objectives = [
    'Brand Awareness',
    'Product Launch',
    'Lead Generation',
    'Sales Conversion',
    'Engagement',
    'Community Building'
  ]

  const categories = [
    'Tech/Gadgets',
    'Fashion/Beauty',
    'Fitness/Health',
    'Food/Cooking',
    'Travel',
    'Gaming',
    'Lifestyle',
    'Education',
    'Entertainment'
  ]

  const niches = [
    'Tech/Gadgets',
    'Fashion/Beauty',
    'Fitness/Health',
    'Food/Cooking',
    'Travel',
    'Gaming',
    'Lifestyle'
  ]

  const handleInputChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
  }

  const handleNicheToggle = (niche) => {
    setFormData(prev => ({
      ...prev,
      target_niches: prev.target_niches.includes(niche)
        ? prev.target_niches.filter(n => n !== niche)
        : [...prev.target_niches, niche]
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    
    if (!formData.campaign_name || !formData.description || !formData.target_audience) {
      alert('Please fill in all required fields')
      return
    }

    try {
      setLoading(true)
      
      const campaignData = {
        ...formData,
        brand_id: user.user_id,
        brand_name: user.name || 'Brand',
        budget: parseInt(formData.budget) || 0,
        status: 'active'
      }

      await createCampaign(campaignData)
      
      alert('Campaign created successfully!')
      navigate('/campaigns')
    } catch (error) {
      console.error('Error creating campaign:', error)
      alert('Failed to create campaign. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="create-campaign-page">
      <div className="page-header">
        <h1>📢 Create New Campaign</h1>
        <p>Launch a new marketing campaign and match with creators</p>
      </div>

      <form onSubmit={handleSubmit} className="campaign-form">
        <div className="form-section">
          <h3>Basic Information</h3>
          
          <div className="form-group">
            <label>Campaign Name *</label>
            <input
              type="text"
              name="campaign_name"
              value={formData.campaign_name}
              onChange={handleInputChange}
              placeholder="e.g., Summer Product Launch 2024"
              required
            />
          </div>

          <div className="form-group">
            <label>Description *</label>
            <textarea
              name="description"
              value={formData.description}
              onChange={handleInputChange}
              placeholder="Describe your campaign goals and what you want to promote..."
              rows="4"
              required
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Campaign Objective *</label>
              <select
                name="objective"
                value={formData.objective}
                onChange={handleInputChange}
                required
              >
                {objectives.map(obj => (
                  <option key={obj} value={obj}>{obj}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Category *</label>
              <select
                name="category"
                value={formData.category}
                onChange={handleInputChange}
                required
              >
                {categories.map(cat => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div className="form-section">
          <h3>Target Audience</h3>
          
          <div className="form-group">
            <label>Target Audience Description *</label>
            <textarea
              name="target_audience"
              value={formData.target_audience}
              onChange={handleInputChange}
              placeholder="Describe your target audience demographics, interests, and behaviors..."
              rows="3"
              required
            />
          </div>

          <div className="form-group">
            <label>Target Creator Niches</label>
            <p className="form-hint">Select the types of creators you want to work with</p>
            <div className="niche-selector">
              {niches.map(niche => (
                <button
                  key={niche}
                  type="button"
                  className={`niche-tag ${formData.target_niches.includes(niche) ? 'selected' : ''}`}
                  onClick={() => handleNicheToggle(niche)}
                >
                  {niche}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="form-section">
          <h3>Campaign Details</h3>
          
          <div className="form-group">
            <label>Content Requirements</label>
            <textarea
              name="content_requirements"
              value={formData.content_requirements}
              onChange={handleInputChange}
              placeholder="Specify content format, style, key messages, hashtags, etc..."
              rows="3"
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Budget ($)</label>
              <input
                type="number"
                name="budget"
                value={formData.budget}
                onChange={handleInputChange}
                placeholder="10000"
                min="0"
              />
            </div>

            <div className="form-group">
              <label>Start Date</label>
              <input
                type="date"
                name="start_date"
                value={formData.start_date}
                onChange={handleInputChange}
              />
            </div>

            <div className="form-group">
              <label>End Date</label>
              <input
                type="date"
                name="end_date"
                value={formData.end_date}
                onChange={handleInputChange}
              />
            </div>
          </div>
        </div>

        <div className="form-actions">
          <button
            type="button"
            onClick={() => navigate('/campaigns')}
            className="btn-secondary"
            disabled={loading}
          >
            Cancel
          </button>
          <button
            type="submit"
            className="btn-primary"
            disabled={loading}
          >
            {loading ? 'Creating...' : '🚀 Create Campaign'}
          </button>
        </div>
      </form>
    </div>
  )
}

export default CreateCampaign
