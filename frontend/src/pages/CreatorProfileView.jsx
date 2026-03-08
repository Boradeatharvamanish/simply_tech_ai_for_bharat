import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getCreatorById } from '../api'

function CreatorProfileView({ user }) {
  const { creatorId } = useParams()
  const navigate = useNavigate()
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadCreatorProfile()
  }, [creatorId])

  const loadCreatorProfile = async () => {
    try {
      setLoading(true)
      const response = await getCreatorById(creatorId)
      setProfile(response.data)
    } catch (error) {
      console.error('Error loading creator profile:', error)
      alert('Failed to load creator profile')
      navigate(-1)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return <div className="loading">Loading creator profile...</div>
  }

  if (!profile) {
    return <div className="empty-state">Creator profile not found</div>
  }

  return (
    <div className="profile-page">
      <div className="profile-container">
        <div className="profile-header">
          <button onClick={() => navigate(-1)} className="btn-secondary">
            ← Back
          </button>
          <h1>👤 Creator Profile</h1>
        </div>

        <div className="profile-content">
          {/* Profile Photo Section */}
          <div className="profile-photo-section">
            <div className="profile-photo-wrapper">
              {profile.profile_photo ? (
                <img src={profile.profile_photo} alt="Profile" className="profile-photo" />
              ) : (
                <div className="profile-photo-placeholder">
                  <span>{profile.name?.charAt(0) || '?'}</span>
                </div>
              )}
            </div>
          </div>

          {/* Basic Info Section */}
          <div className="profile-section">
            <h2>Basic Information</h2>
            <div className="profile-fields">
              <div className="profile-field">
                <label>Name</label>
                <p>{profile.name || 'Not set'}</p>
              </div>

              <div className="profile-field">
                <label>Niche</label>
                <p>{profile.niche || 'Not set'}</p>
              </div>

              <div className="profile-field full-width">
                <label>Bio</label>
                <p>{profile.bio || 'No bio added yet'}</p>
              </div>
            </div>
          </div>

          {/* Social Media Stats */}
          <div className="profile-section">
            <h2>📊 Social Media Stats</h2>
            <div className="profile-fields">
              <div className="profile-field">
                <label>Instagram Followers</label>
                <p className="stat-value">{(profile.instagram_followers || 0).toLocaleString()}</p>
              </div>

              <div className="profile-field">
                <label>YouTube Subscribers</label>
                <p className="stat-value">{(profile.youtube_subscribers || 0).toLocaleString()}</p>
              </div>

              <div className="profile-field">
                <label>Engagement Rate</label>
                <p className="stat-value">{profile.engagement_rate || 0}%</p>
              </div>
            </div>
          </div>

          {/* Social Media Links */}
          <div className="profile-section">
            <h2>🔗 Social Media Links</h2>
            <div className="profile-fields">
              <div className="profile-field full-width">
                <label>Instagram Profile</label>
                {profile.instagram_url ? (
                  <a href={profile.instagram_url} target="_blank" rel="noopener noreferrer" className="social-link">
                    📷 {profile.instagram_url}
                  </a>
                ) : (
                  <p>Not set</p>
                )}
              </div>

              <div className="profile-field full-width">
                <label>YouTube Channel</label>
                {profile.youtube_url ? (
                  <a href={profile.youtube_url} target="_blank" rel="noopener noreferrer" className="social-link">
                    🎥 {profile.youtube_url}
                  </a>
                ) : (
                  <p>Not set</p>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default CreatorProfileView
