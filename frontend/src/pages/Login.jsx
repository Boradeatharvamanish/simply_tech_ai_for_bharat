import { useState } from 'react'
import { login } from '../api'

function Login({ onLogin, onSwitchToRegister }) {
  const [role, setRole] = useState('creator') // 'creator' or 'brand'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)

    try {
      const response = await login({ email, password, role })
      const userData = { ...response.data, role }
      localStorage.setItem('token', response.data.access_token)
      localStorage.setItem('user', JSON.stringify(userData))
      localStorage.setItem('role', role)
      onLogin(userData)
    } catch (err) {
      setError(err.response?.data?.message || 'Login failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container" style={{ maxWidth: '450px', marginTop: '60px' }}>
      <div className="card">
        <h2 style={{ textAlign: 'center', marginBottom: '8px' }}>Welcome Back</h2>
        <p style={{ textAlign: 'center', color: '#666', marginBottom: '24px', fontSize: '14px' }}>
          Sign in to your account
        </p>
        
        {error && <div className="error">{error}</div>}

        <form onSubmit={handleSubmit}>
          {/* Role Selection */}
          <div style={{ marginBottom: '20px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontWeight: '600' }}>
              I am a
            </label>
            <div style={{ display: 'flex', gap: '12px' }}>
              <button
                type="button"
                onClick={() => setRole('creator')}
                style={{
                  flex: 1,
                  padding: '12px',
                  border: role === 'creator' ? '2px solid #667eea' : '2px solid #ddd',
                  borderRadius: '8px',
                  background: role === 'creator' ? '#f0f4ff' : 'white',
                  cursor: 'pointer',
                  fontWeight: '600',
                  color: role === 'creator' ? '#667eea' : '#666'
                }}
              >
                🎬 Creator
              </button>
              <button
                type="button"
                onClick={() => setRole('brand')}
                style={{
                  flex: 1,
                  padding: '12px',
                  border: role === 'brand' ? '2px solid #667eea' : '2px solid #ddd',
                  borderRadius: '8px',
                  background: role === 'brand' ? '#f0f4ff' : 'white',
                  cursor: 'pointer',
                  fontWeight: '600',
                  color: role === 'brand' ? '#667eea' : '#666'
                }}
              >
                🏢 Brand
              </button>
            </div>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontWeight: '600' }}>
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder={role === 'creator' ? 'creator@example.com' : 'brand@example.com'}
              style={{
                width: '100%',
                padding: '10px',
                border: '1px solid #ddd',
                borderRadius: '6px',
                fontSize: '14px'
              }}
              required
            />
          </div>

          <div style={{ marginBottom: '24px' }}>
            <label style={{ display: 'block', marginBottom: '8px', fontWeight: '600' }}>
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              style={{
                width: '100%',
                padding: '10px',
                border: '1px solid #ddd',
                borderRadius: '6px',
                fontSize: '14px'
              }}
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            style={{ width: '100%' }}
            disabled={loading}
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div style={{ marginTop: '20px', textAlign: 'center' }}>
          <p style={{ fontSize: '14px', color: '#666' }}>
            Don't have an account?{' '}
            <button
              onClick={onSwitchToRegister}
              style={{
                background: 'none',
                border: 'none',
                color: '#667eea',
                cursor: 'pointer',
                textDecoration: 'underline',
                fontSize: '14px',
                fontWeight: '600'
              }}
            >
              Create Account
            </button>
          </p>
        </div>

        <div style={{ marginTop: '20px', padding: '16px', background: '#f7fafc', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
          <p style={{ fontSize: '13px', fontWeight: '700', marginBottom: '12px', color: '#2d3748' }}>
            Test Accounts:
          </p>
          <div style={{ marginBottom: '10px' }}>
            <p style={{ fontSize: '12px', fontWeight: '600', color: '#667eea', marginBottom: '4px' }}>
              Creator Account:
            </p>
            <p style={{ fontSize: '11px', color: '#4a5568', marginBottom: '2px' }}>
              Email: <code style={{ background: '#fff', padding: '2px 6px', borderRadius: '3px', fontSize: '11px' }}>shwetali@google.com</code>
            </p>
            <p style={{ fontSize: '11px', color: '#4a5568' }}>
              Password: <code style={{ background: '#fff', padding: '2px 6px', borderRadius: '3px', fontSize: '11px' }}>Atharva@30</code>
            </p>
          </div>
          <div style={{ marginBottom: '10px' }}>
            <p style={{ fontSize: '12px', fontWeight: '600', color: '#667eea', marginBottom: '4px' }}>
              Brand Account:
            </p>
            <p style={{ fontSize: '11px', color: '#4a5568', marginBottom: '2px' }}>
              Email: <code style={{ background: '#fff', padding: '2px 6px', borderRadius: '3px', fontSize: '11px' }}>borademathy2004@gmail.com</code>
            </p>
            <p style={{ fontSize: '11px', color: '#4a5568' }}>
              Password: <code style={{ background: '#fff', padding: '2px 6px', borderRadius: '3px', fontSize: '11px' }}>Atharva@30</code>
            </p>
          </div>
          <p style={{ fontSize: '11px', color: '#718096', marginTop: '10px', fontStyle: 'italic' }}>
            Note: You can also create your own account using the registration page.
          </p>
        </div>
      </div>
    </div>
  )
}

export default Login
