import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { supabase } from '../services/supabase'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()

  const redirectTo = location.state?.from?.pathname || '/predict'

  async function handleSubmit(e) {
    e.preventDefault()
    if (loading) return
    setError('')
    setLoading(true)
    try {
      const { error } = await supabase.auth.signInWithPassword({ email, password })
      if (error) throw error
      navigate(redirectTo, { replace: true })
    } catch (err) {
      setError(err.message || 'Đăng nhập thất bại')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="career-app">
      <header className="topbar">
        <div className="brand"><span className="brand-icon" aria-hidden="true">CP</span>CareerPredict</div>
        <span className="top-note">Đăng nhập quản trị</span>
      </header>
      <main className="shell" style={{ display: 'flex', justifyContent: 'center', paddingTop: '4rem' }}>
        <section className="panel" style={{ maxWidth: 400, width: '100%' }}>
          <h2>Đăng nhập</h2>
          <form onSubmit={handleSubmit}>
            <fieldset disabled={loading} style={{ border: 'none', padding: 0 }}>
              <div className="form-grid" style={{ gridTemplateColumns: '1fr' }}>
                <label>Email
                  <input
                    type="email"
                    required
                    placeholder="admin@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </label>
                <label>Mật khẩu
                  <input
                    type="password"
                    required
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
                </label>
              </div>
              {error && <p className="notice" role="alert" style={{ marginTop: '0.75rem' }}>{error}</p>}
              <button className="primary" type="submit" style={{ marginTop: '1rem', width: '100%' }}>
                {loading ? 'Đang đăng nhập…' : 'Đăng nhập →'}
              </button>
            </fieldset>
          </form>
          <p style={{ marginTop: '1.5rem', textAlign: 'center' }}>
            <a href="/predict">← Về trang chủ</a>
          </p>
        </section>
      </main>
    </div>
  )
}

