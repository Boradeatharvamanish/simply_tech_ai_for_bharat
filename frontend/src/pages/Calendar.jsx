import { useState, useEffect } from 'react'
import { getContentCalendar, getAssignments } from '../api'

function Calendar({ user }) {
  const [assignments, setAssignments] = useState([])
  const [loading, setLoading] = useState(true)
  const [currentDate, setCurrentDate] = useState(new Date())
  const [selectedDate, setSelectedDate] = useState(null)
  const [selectedAssignments, setSelectedAssignments] = useState([])

  useEffect(() => {
    loadCalendarData()
  }, [user])

  const loadCalendarData = async () => {
    try {
      setLoading(true)
      // Try calendar endpoint first, fallback to assignments
      let response
      try {
        response = await getContentCalendar(user.id)
      } catch {
        response = await getAssignments(user.id, user.role)
      }
      setAssignments(response.data || [])
    } catch (error) {
      console.error('Error loading calendar:', error)
      setAssignments([])
    } finally {
      setLoading(false)
    }
  }

  const getDaysInMonth = (date) => {
    const year = date.getFullYear()
    const month = date.getMonth()
    const firstDay = new Date(year, month, 1)
    const lastDay = new Date(year, month + 1, 0)
    const daysInMonth = lastDay.getDate()
    const startingDayOfWeek = firstDay.getDay()
    
    return { daysInMonth, startingDayOfWeek, year, month }
  }

  const getAssignmentsForDate = (date) => {
    return assignments.filter(assignment => {
      if (!assignment.deadline) return false
      const deadlineDate = new Date(assignment.deadline)
      return (
        deadlineDate.getDate() === date.getDate() &&
        deadlineDate.getMonth() === date.getMonth() &&
        deadlineDate.getFullYear() === date.getFullYear()
      )
    })
  }

  const isUrgent = (deadline) => {
    if (!deadline) return false
    const deadlineDate = new Date(deadline)
    const now = new Date()
    const diffHours = (deadlineDate - now) / (1000 * 60 * 60)
    return diffHours > 0 && diffHours < 48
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

  const handleDateClick = (date) => {
    setSelectedDate(date)
    setSelectedAssignments(getAssignmentsForDate(date))
  }

  const handlePrevMonth = () => {
    setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() - 1))
  }

  const handleNextMonth = () => {
    setCurrentDate(new Date(currentDate.getFullYear(), currentDate.getMonth() + 1))
  }

  const handleToday = () => {
    setCurrentDate(new Date())
  }

  const { daysInMonth, startingDayOfWeek, year, month } = getDaysInMonth(currentDate)
  const monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 
                      'July', 'August', 'September', 'October', 'November', 'December']
  const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

  if (loading) {
    return <div className="loading">Loading calendar...</div>
  }

  return (
    <div className="calendar-page">
      <div className="page-header">
        <h1>📅 Content Calendar</h1>
        <p>Track your assignment deadlines</p>
      </div>

      <div className="calendar-container">
        <div className="calendar-header">
          <button onClick={handlePrevMonth} className="btn-secondary">← Prev</button>
          <div className="calendar-title">
            <h2>{monthNames[month]} {year}</h2>
            <button onClick={handleToday} className="btn-today">Today</button>
          </div>
          <button onClick={handleNextMonth} className="btn-secondary">Next →</button>
        </div>

        <div className="calendar-grid">
          {dayNames.map(day => (
            <div key={day} className="calendar-day-name">{day}</div>
          ))}
          
          {Array.from({ length: startingDayOfWeek }).map((_, i) => (
            <div key={`empty-${i}`} className="calendar-day empty"></div>
          ))}
          
          {Array.from({ length: daysInMonth }).map((_, i) => {
            const day = i + 1
            const date = new Date(year, month, day)
            const dayAssignments = getAssignmentsForDate(date)
            const isToday = 
              date.getDate() === new Date().getDate() &&
              date.getMonth() === new Date().getMonth() &&
              date.getFullYear() === new Date().getFullYear()
            const hasUrgent = dayAssignments.some(a => isUrgent(a.deadline))
            
            return (
              <div 
                key={day} 
                className={`calendar-day ${isToday ? 'today' : ''} ${hasUrgent ? 'urgent' : ''}`}
                onClick={() => handleDateClick(date)}
              >
                <div className="day-number">{day}</div>
                {dayAssignments.length > 0 && (
                  <div className="day-assignments">
                    {dayAssignments.slice(0, 3).map((assignment, idx) => (
                      <div 
                        key={idx}
                        className="assignment-dot"
                        style={{ background: getStatusColor(assignment.status) }}
                        title={assignment.campaign_name}
                      ></div>
                    ))}
                    {dayAssignments.length > 3 && (
                      <span className="more-count">+{dayAssignments.length - 3}</span>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>

        <div className="calendar-legend">
          <div className="legend-item">
            <div className="legend-dot" style={{ background: '#f59e0b' }}></div>
            <span>Pending</span>
          </div>
          <div className="legend-item">
            <div className="legend-dot" style={{ background: '#3b82f6' }}></div>
            <span>Accepted</span>
          </div>
          <div className="legend-item">
            <div className="legend-dot" style={{ background: '#8b5cf6' }}></div>
            <span>In Progress</span>
          </div>
          <div className="legend-item">
            <div className="legend-dot" style={{ background: '#10b981' }}></div>
            <span>Submitted</span>
          </div>
          <div className="legend-item">
            <div className="legend-dot urgent-indicator"></div>
            <span>Urgent (&lt; 48h)</span>
          </div>
        </div>
      </div>

      {selectedDate && (
        <div className="date-details">
          <h3>📅 {selectedDate.toLocaleDateString('en-US', { 
            weekday: 'long', 
            year: 'numeric', 
            month: 'long', 
            day: 'numeric' 
          })}</h3>
          
          {selectedAssignments.length === 0 ? (
            <p className="no-assignments">No assignments due on this date</p>
          ) : (
            <div className="assignments-list">
              {selectedAssignments.map((assignment) => (
                <div key={assignment.assignment_id} className="assignment-detail-card">
                  <div className="assignment-detail-header">
                    <h4>{assignment.campaign_name || 'Assignment'}</h4>
                    <span 
                      className="status-badge"
                      style={{ background: getStatusColor(assignment.status) }}
                    >
                      {assignment.status}
                    </span>
                  </div>
                  <p className="assignment-brief">{assignment.brief}</p>
                  <div className="assignment-meta">
                    <span>💰 ${(assignment.budget || 0).toLocaleString()}</span>
                    {isUrgent(assignment.deadline) && (
                      <span className="urgent-badge">⚠️ Urgent</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default Calendar
