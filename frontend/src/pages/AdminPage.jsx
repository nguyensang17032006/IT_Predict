import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { supabase } from '../services/supabase'
import { useAdminCrawler } from '../hooks/useAdminCrawler'

import SystemHealthHeader from '../components/admin/SystemHealthHeader'
import PipelineControlPanel from '../components/admin/PipelineControlPanel'
import TerminalLogConsole from '../components/admin/TerminalLogConsole'

/**
 * VIEW CONTAINER (MVVM PATTERN):
 * Kết nối ViewModel (useAdminCrawler) và các View Component con độc lập.
 */
export default function AdminPage() {
  const { session } = useAuth()
  const navigate = useNavigate()
  const user = session?.user

  // Khởi tạo ViewModel
  const vm = useAdminCrawler()

  async function handleLogout() {
    await supabase.auth.signOut()
    navigate('/', { replace: true })
  }

  return (
    <div className="career-app">
      {/* Topbar Navigation */}
      <header className="topbar">
        <div className="brand">
          <span className="brand-icon" aria-hidden="true">CP</span>
          CareerPredict
          <span className="pill" style={{ background: '#384ab8', color: '#fff', fontWeight: 700, marginLeft: 8 }}>
            Admin Panel
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <button
            onClick={() => navigate('/predict')}
            style={{
              background: '#f4f6ff',
              border: '1px solid #cbd5e9',
              borderRadius: 8,
              padding: '6px 12px',
              fontSize: '0.86rem',
              fontWeight: 600,
              color: '#263a95',
            }}
          >
            ← Về trang dự đoán
          </button>
          <span className="top-note" style={{ fontSize: '0.85rem' }}>
            {user?.email}
          </span>
          <button
            onClick={handleLogout}
            style={{
              background: 'transparent',
              border: '1px solid #cbd5e9',
              borderRadius: 8,
              padding: '6px 12px',
              fontSize: '0.86rem',
              fontWeight: 600,
              color: '#d32f2f',
            }}
          >
            Đăng xuất
          </button>
        </div>
      </header>

      <main className="shell">
        {/* Intro Banner */}
        <section className="intro">
          <p className="eyebrow">QUẢN TRỊ DỮ LIỆU & CRAWLER PIPELINE</p>

        </section>

        {/* Thông báo lỗi nếu có */}
        {vm.actionError && (
          <div className="notice" role="alert" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span>{vm.actionError}</span>
            <button
              onClick={() => vm.setActionError('')}
              style={{ background: 'transparent', border: 'none', cursor: 'pointer', fontWeight: 'bold' }}
            >
              ✕
            </button>
          </div>
        )}

        {/* 1. Trạng thái các dịch vụ */}
        <SystemHealthHeader status={vm.status} />



        {/* 3. Bảng điều khiển Pipeline */}
        <PipelineControlPanel
          isRunning={vm.status.is_running}
          onStart={vm.startCrawl}
          onStop={vm.stopCrawl}
        />

        {/* 4. Terminal Console Live Logs */}
        <TerminalLogConsole
          status={vm.status}
          progressPercent={vm.progressPercent}
          autoScroll={vm.autoScroll}
          onToggleAutoScroll={vm.setAutoScroll}
          onClearLogs={vm.clearLogs}
          logTerminalRef={vm.logTerminalRef}
        />
      </main>
    </div>
  )
}
