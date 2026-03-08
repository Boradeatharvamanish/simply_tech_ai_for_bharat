import { useState, useEffect } from 'react'
import { getNotifications, markNotificationRead } from '../api'

function Notifications({ user }) {
  const [notifications, setNotifications] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all') // all, unread, read

  useEffect(() => {
    loadNotifications()
  }, [user])

  const loadNotifications = async () => {
    try {
      setLoading(true)
      const userId = user.user_id || user.id || user.creator_id
      const response = await getNotifications(userId)
      const data = response.data
      setNotifications(Array.isArray(data) ? data : [])
    } catch (error) {
      console.error('Error loading notifications:', error)
      setNotifications([])
    } finally {
      setLoading(false)
    }
  }

  const handleMarkAsRead = async (notificationId) => {
    try {
      await markNotificationRead(notificationId)
      await loadNotifications()
    } catch (error) {
      console.error('Error marking notification as read:', error)
    }
  }

  const handleMarkAllAsRead = async () => {
    try {
      const unreadNotifications = notifications.filter(n => !n.read)
      await Promise.all(
        unreadNotifications.map(n => markNotificationRead(n.notification_id))
      )
      await loadNotifications()
    } catch (error) {
      console.error('Error marking all as read:', error)
    }
  }

  const getNotificationIcon = (type) => {
    const icons = {
      assignment_created: '📋',
      assignment_accepted: '✅',
      assignment_submitted: '📤',
      assignment_completed: '🎉',
      deadline_reminder: '⏰',
      campaign_update: '📢',
      match_found: '🎯',
      message_received: '💬',
      default: '🔔'
    }
    return icons[type] || icons.default
  }

  const getNotificationColor = (type) => {
    const colors = {
      assignment_created: '#3b82f6',
      assignment_accepted: '#10b981',
      assignment_submitted: '#8b5cf6',
      assignment_completed: '#059669',
      deadline_reminder: '#f59e0b',
      campaign_update: '#667eea',
      match_found: '#ec4899',
      message_received: '#06b6d4',
      default: '#6b7280'
    }
    return colors[type] || colors.default
  }

  const formatTimestamp = (timestamp) => {
    if (!timestamp) return 'Just now'
    const date = new Date(timestamp)
    const now = new Date()
    const diffMs = now - date
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)

    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    if (diffDays < 7) return `${diffDays}d ago`
    return date.toLocaleDateString()
  }

  const filteredNotifications = notifications.filter(n => {
    if (filter === 'unread') return !n.read
    if (filter === 'read') return n.read
    return true
  })

  const unreadCount = notifications.filter(n => !n.read).length

  if (loading) {
    return <div className="loading">Loading notifications...</div>
  }

  return (
    <div className="notifications-page">
      <div className="page-header">
        <h1>🔔 Notifications</h1>
        <p>Stay updated with your activity</p>
      </div>

      <div className="notifications-controls">
        <div className="notification-filters">
          <button 
            className={`filter-btn ${filter === 'all' ? 'active' : ''}`}
            onClick={() => setFilter('all')}
          >
            All ({notifications.length})
          </button>
          <button 
            className={`filter-btn ${filter === 'unread' ? 'active' : ''}`}
            onClick={() => setFilter('unread')}
          >
            Unread ({unreadCount})
          </button>
          <button 
            className={`filter-btn ${filter === 'read' ? 'active' : ''}`}
            onClick={() => setFilter('read')}
          >
            Read ({notifications.length - unreadCount})
          </button>
        </div>
        
        {unreadCount > 0 && (
          <button 
            onClick={handleMarkAllAsRead}
            className="btn-secondary"
          >
            Mark All as Read
          </button>
        )}
      </div>

      {filteredNotifications.length === 0 ? (
        <div className="empty-state">
          <p>{filter === 'unread' ? 'No unread notifications' : 'No notifications'}</p>
        </div>
      ) : (
        <div className="notifications-list">
          {filteredNotifications.map((notification) => (
            <div 
              key={notification.notification_id} 
              className={`notification-item ${notification.read ? 'read' : 'unread'}`}
              onClick={() => !notification.read && handleMarkAsRead(notification.notification_id)}
            >
              <div 
                className="notification-icon"
                style={{ background: getNotificationColor(notification.type) }}
              >
                {getNotificationIcon(notification.type)}
              </div>
              
              <div className="notification-content">
                <h4>{notification.title || 'Notification'}</h4>
                <p>{notification.message}</p>
                <span className="notification-time">
                  {formatTimestamp(notification.timestamp || notification.created_at)}
                </span>
              </div>
              
              {!notification.read && (
                <div className="unread-indicator"></div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default Notifications
