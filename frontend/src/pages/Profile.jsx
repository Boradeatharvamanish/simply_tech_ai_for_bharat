import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { getCreatorById } from '../api'

function Profile({ user, onLogout }) {
  const navigate = useNavigate()
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [editing, setEditing] = useState(false)
  const [profilePhoto, setProfilePhoto] = useState(null)
  const [formData, setFormData] = useState({
    name: '',
    bio: '',
    niche: '',
    instagram_followers: 0,
    youtube_subscribers: 0,
    instagram_url: '',
    youtube_url: '',
    engagement_rate: 0
  })

  useEffect(() => {
    loadProfile()
  }, [user])

  const loadProfile = async () => {
    try {
      setLoading(true)
      // Use creator_id as primary field (returned by auth handler)
      let userId = user.creator_id || user.user_id || user.id || user.sub
      
      console.log('Loading profile for user:', userId, 'Full user object:', user)
      
      // If we have profile data in user object, use it directly
      if (user.instagram_followers || user.youtube_subscribers) {
        console.log('Using profile data from user object')
        const profileData = {
          name: user.name || user.email?.split('@')[0] || 'User',
          bio: user.bio || `Content creator specializing in ${user.niche || 'creating engaging content'}`,
          niche: user.niche || 'General',
          instagram_followers: user.instagram_followers || 0,
          youtube_subscribers: user.youtube_subscribers || 0,
          instagram_url: user.instagram_url || `https://instagram.com/${user.email?.split('@')[0] || 'creator'}`,
          youtube_url: user.youtube_url || `https://youtube.com/@${user.email?.split('@')[0] || 'creator'}`,
          engagement_rate: user.engagement_rate || 0
        }
        
        setProfile(profileData)
        setFormData(profileData)
        setLoading(false)
        return
      }
      
      // If no valid ID, use fallback
      if (!userId || userId === 'undefined') {
        console.log('No valid user ID, using fallback data')
        const fallbackData = {
          name: user.name || user.email?.split('@')[0] || 'User',
          bio: user.bio || `Content creator passionate about ${user.niche || 'creating engaging content'}`,
          niche: user.niche || 'General',
          instagram_followers: 10000,
          youtube_subscribers: 6000,
          instagram_url: `https://instagram.com/${user.email?.split('@')[0] || 'creator'}`,
          youtube_url: `https://youtube.com/@${user.email?.split('@')[0] || 'creator'}`,
          engagement_rate: 5.5
        }
        
        setProfile(fallbackData)
        setFormData(fallbackData)
        setLoading(false)
        return
      }
      
      // Try to fetch from API
      const response = await getCreatorById(userId)
      const data = response.data
      
      setProfile(data)
      setFormData({
        name: data.name || '',
        bio: data.bio || '',
        niche: data.niche || '',
        instagram_followers: data.instagram_followers || 0,
        youtube_subscribers: data.youtube_subscribers || 0,
        instagram_url: data.instagram_url || '',
        youtube_url: data.youtube_url || '',
        engagement_rate: data.engagement_rate || 0
      })
      
      if (data.profile_photo) {
        setProfilePhoto(data.profile_photo)
      }
    } catch (error) {
      console.error('Error loading profile:', error)
      // If API fails, use user object data as fallback
      if (user) {
        const fallbackData = {
          name: user.name || user.email?.split('@')[0] || 'User',
          bio: user.bio || `Content creator specializing in ${user.niche || 'creating engaging content'}`,
          niche: user.niche || 'General',
          instagram_followers: user.instagram_followers || 10000,
          youtube_subscribers: user.youtube_subscribers || 6000,
          instagram_url: user.instagram_url || `https://instagram.com/${user.email?.split('@')[0] || 'creator'}`,
          youtube_url: user.youtube_url || `https://youtube.com/@${user.email?.split('@')[0] || 'creator'}`,
          engagement_rate: user.engagement_rate || 5.5
        }
        
        setProfile(fallbackData)
        setFormData(fallbackData)
      }
    } finally {
      setLoading(false)
    }
  }

  const handlePhotoChange = (e) => {
    const file = e.target.files[0]
    if (file) {
      const reader = new FileReader()
      reader.onloadend = () => {
        setProfilePhoto(reader.result)
      }
      reader.readAsDataURL(file)
    }
  }

  const handleInputChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
  }

  const handleSave = async () => {
    // In a real app, you'd call an API to update the profile
    console.log('Saving profile:', formData)
    setEditing(false)
    // Update local profile state
    setProfile({ ...profile, ...formData, profile_photo: profilePhoto })
  }

  const handleLogout = () => {
    if (window.confirm('Are you sure you want to logout?')) {
      onLogout()
      navigate('/login')
    }
  }

  if (loading) {
    return <div className="loading">Loading profile...</div>
  }

  return (
    <div className="profile-page">
      <div className="profile-container">
        <div className="profile-header">
          <h1>👤 My Profile</h1>
          {!editing && (
            <button onClick={() => setEditing(true)} className="btn-secondary">
              ✏️ Edit Profile
            </button>
          )}
        </div>

        <div className="profile-content">
          {/* Profile Photo Section */}
          <div className="profile-photo-section">
            <div className="profile-photo-wrapper">
              {profilePhoto ? (
                <img src={profilePhoto} alt="Profile" className="profile-photo" />
              ) : (
                <div className="profile-photo-placeholder">
                  <span>{formData.name?.charAt(0) || '?'}</span>
                </div>
              )}
            </div>
            {editing && (
              <div className="photo-upload">
                <label htmlFor="photo-upload" className="btn-secondary">
                  📷 Change Photo
                </label>
                <input
                  id="photo-upload"
                  type="file"
                  accept="image/*"
                  onChange={handlePhotoChange}
                  style={{ display: 'none' }}
                />
              </div>
            )}
          </div>

          {/* Basic Info Section */}
          <div className="profile-section">
            <h2>Basic Information</h2>
            <div className="profile-fields">
              <div className="profile-field">
                <label>Name</label>
                {editing ? (
                  <input
                    type="text"
                    name="name"
                    value={formData.name}
                    onChange={handleInputChange}
                    className="profile-input"
                  />
                ) : (
                  <p>{profile?.name || 'Not set'}</p>
                )}
              </div>

              <div className="profile-field">
                <label>Niche</label>
                {editing ? (
                  <input
                    type="text"
                    name="niche"
                    value={formData.niche}
                    onChange={handleInputChange}
                    className="profile-input"
                    placeholder="e.g., Tech, Fashion, Gaming"
                  />
                ) : (
                  <p>{profile?.niche || 'Not set'}</p>
                )}
              </div>

              <div className="profile-field full-width">
                <label>Bio</label>
                {editing ? (
                  <textarea
                    name="bio"
                    value={formData.bio}
                    onChange={handleInputChange}
                    className="profile-textarea"
                    placeholder="Tell us about yourself..."
                    rows="4"
                  />
                ) : (
                  <p>{profile?.bio || 'No bio added yet'}</p>
                )}
              </div>
            </div>
          </div>

          {/* Social Media Stats */}
          <div className="profile-section">
            <h2>📊 Social Media Stats</h2>
            <div className="profile-fields">
              <div className="profile-field">
                <label>Instagram Followers</label>
                {editing ? (
                  <input
                    type="number"
                    name="instagram_followers"
                    value={formData.instagram_followers}
                    onChange={handleInputChange}
                    className="profile-input"
                  />
                ) : (
                  <p className="stat-value">{(profile?.instagram_followers || 0).toLocaleString()}</p>
                )}
              </div>

              <div className="profile-field">
                <label>YouTube Subscribers</label>
                {editing ? (
                  <input
                    type="number"
                    name="youtube_subscribers"
                    value={formData.youtube_subscribers}
                    onChange={handleInputChange}
                    className="profile-input"
                  />
                ) : (
                  <p className="stat-value">{(profile?.youtube_subscribers || 0).toLocaleString()}</p>
                )}
              </div>

              <div className="profile-field">
                <label>Engagement Rate</label>
                {editing ? (
                  <input
                    type="number"
                    name="engagement_rate"
                    value={formData.engagement_rate}
                    onChange={handleInputChange}
                    className="profile-input"
                    step="0.1"
                  />
                ) : (
                  <p className="stat-value">{profile?.engagement_rate || 0}%</p>
                )}
              </div>
            </div>
          </div>

          {/* Social Media Links */}
          <div className="profile-section">
            <h2>🔗 Social Media Links</h2>
            <div className="profile-fields">
              <div className="profile-field full-width">
                <label>Instagram Profile</label>
                {editing ? (
                  <input
                    type="url"
                    name="instagram_url"
                    value={formData.instagram_url}
                    onChange={handleInputChange}
                    className="profile-input"
                    placeholder="https://instagram.com/username"
                  />
                ) : profile?.instagram_url ? (
                  <a href={profile.instagram_url} target="_blank" rel="noopener noreferrer" className="social-link">
                    📷 {profile.instagram_url}
                  </a>
                ) : (
                  <p>Not set</p>
                )}
              </div>

              <div className="profile-field full-width">
                <label>YouTube Channel</label>
                {editing ? (
                  <input
                    type="url"
                    name="youtube_url"
                    value={formData.youtube_url}
                    onChange={handleInputChange}
                    className="profile-input"
                    placeholder="https://youtube.com/@username"
                  />
                ) : profile?.youtube_url ? (
                  <a href={profile.youtube_url} target="_blank" rel="noopener noreferrer" className="social-link">
                    🎥 {profile.youtube_url}
                  </a>
                ) : (
                  <p>Not set</p>
                )}
              </div>
            </div>
          </div>

          {/* Action Buttons */}
          {editing && (
            <div className="profile-actions">
              <button onClick={handleSave} className="btn-primary">
                💾 Save Changes
              </button>
              <button onClick={() => setEditing(false)} className="btn-secondary">
                ❌ Cancel
              </button>
            </div>
          )}
        </div>

        {/* Logout Button at Bottom */}
        <div className="profile-footer">
          <button onClick={handleLogout} className="btn-logout">
            🚪 Logout
          </button>
        </div>
      </div>
    </div>
  )
}

export default Profile
