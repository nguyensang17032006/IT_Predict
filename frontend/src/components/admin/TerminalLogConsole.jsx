export default function TerminalLogConsole({
  status,
  progressPercent,
  autoScroll,
  onToggleAutoScroll,
  onClearLogs,
  logTerminalRef,
}) {
  return (
    <section className="panel">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10, marginBottom: 16 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.25rem' }}>🖥️ Terminal Nhật Ký Crawler (Clean Architecture Logs)</h2>
          <p className="muted" style={{ margin: '4px 0 0' }}>
            Theo dõi tiến trình cào và đồng bộ Supabase theo thời gian thực.
          </p>
        </div>

        {/* Trạng thái thực tế */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          {status.is_running && (
            <span className="pill" style={{ background: '#fef3c7', color: '#b45309', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 6 }}>
              <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#b45309', display: 'inline-block' }}></span>
              Đang chạy ({status.current_step_index}/{status.total_steps})
            </span>
          )}
          {status.status === 'success' && (
            <span className="pill" style={{ background: '#dcfce7', color: '#15803d', fontWeight: 700 }}>
              ✔ Hoàn thành
            </span>
          )}
          {status.status === 'error' && (
            <span className="pill" style={{ background: '#fee2e2', color: '#b91c1c', fontWeight: 700 }}>
              ✖ Lỗi thực thi
            </span>
          )}
          {status.status === 'stopped' && (
            <span className="pill" style={{ background: '#f1f5f9', color: '#475569', fontWeight: 700 }}>
              ■ Đã dừng
            </span>
          )}
        </div>
      </div>

      {/* Progress Bar */}
      {status.is_running && (
        <div style={{ marginBottom: 16 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: 6 }}>
            <span>
              <strong>Đang thực hiện:</strong> {status.current_step_name}
            </span>
            <span style={{ fontWeight: 700 }}>{progressPercent}%</span>
          </div>
          <div style={{ width: '100%', height: 10, background: '#e2e8f0', borderRadius: 999, overflow: 'hidden' }}>
            <div
              style={{
                width: `${progressPercent}%`,
                height: '100%',
                background: 'linear-gradient(90deg, #384ab8, #60a5fa)',
                transition: 'width 0.4s ease',
              }}
            />
          </div>
        </div>
      )}

      {/* Bar Controls */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8, fontSize: '0.82rem' }}>
        <div style={{ color: '#64748b' }}>
          {status.started_at && <span>Bắt đầu: {status.started_at}</span>}
          {status.finished_at && <span> | Kết thúc: {status.finished_at}</span>}
        </div>
        <div style={{ display: 'flex', gap: 12 }}>
          <label style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 5, fontSize: '0.82rem' }}>
            <input type="checkbox" checked={autoScroll} onChange={(e) => onToggleAutoScroll(e.target.checked)} />
            Tự động cuộn
          </label>
          <button
            onClick={onClearLogs}
            style={{ background: 'transparent', border: 'none', color: '#384ab8', cursor: 'pointer', padding: 0 }}
          >
            Xóa màn hình
          </button>
        </div>
      </div>

      {/* Terminal Screen */}
      <div
        ref={logTerminalRef}
        style={{
          background: '#0f172a',
          color: '#38bdf8',
          fontFamily: 'Consolas, Monaco, "Courier New", monospace',
          fontSize: '0.85rem',
          lineHeight: 1.5,
          padding: '16px',
          borderRadius: 10,
          minHeight: 260,
          maxHeight: 460,
          overflowY: 'auto',
          boxShadow: 'inset 0 2px 6px rgba(0, 0, 0, 0.4)',
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-all',
        }}
      >
        {status.logs.length === 0 ? (
          <span style={{ color: '#475569' }}>
            Chưa có nhật ký hoạt động nào. Hãy nhấn một trong các nút ở trên để bắt đầu pipeline.
          </span>
        ) : (
          status.logs.map((line, index) => {
            let color = '#94a3b8'
            if (line.includes('BẮT ĐẦU') || line.includes('▶')) color = '#38bdf8'
            else if (line.includes('✔') || line.includes('HOÀN THÀNH') || line.includes('🎉')) color = '#4ade80'
            else if (line.includes('❌') || line.includes('[LỖI]') || line.includes('error')) color = '#f87171'
            else if (line.includes('⚠') || line.includes('WARNING')) color = '#fbbf24'
            else if (line.includes('☁️')) color = '#a78bfa'

            return (
              <div key={index} style={{ color, marginBottom: 2 }}>
                {line}
              </div>
            )
          })
        )}
      </div>
    </section>
  )
}

