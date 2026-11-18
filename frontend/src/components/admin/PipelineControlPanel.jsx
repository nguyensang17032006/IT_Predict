export default function PipelineControlPanel({ isRunning, onStart, onStop }) {
  return (
    <section className="panel" style={{ marginBottom: 28 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12, marginBottom: 20 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.25rem' }}>Bảng Điều Khiển Pipeline Tuần Tự</h2>

        </div>

        {isRunning ? (
          <button
            onClick={onStop}
            style={{
              background: '#dc2626',
              color: '#fff',
              border: 'none',
              borderRadius: 8,
              padding: '10px 20px',
              fontWeight: 700,
              fontSize: '0.9rem',
              display: 'flex',
              alignItems: 'center',
              gap: 8,
            }}
          >
            Dừng tiến trình
          </button>
        ) : (
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <button
              onClick={() => onStart('all')}
              style={{
                background: 'linear-gradient(135deg, #384ab8 0%, #1e293b 100%)',
                color: '#fff',
                border: 'none',
                borderRadius: 8,
                padding: '10px 22px',
                fontWeight: 700,
                fontSize: '0.95rem',
                boxShadow: '0 4px 12px rgba(56, 74, 184, 0.25)',
                display: 'flex',
                alignItems: 'center',
                gap: 8,
              }}
            >
              Chạy Toàn Bộ Tuần Tự (3 Nguồn + Tiền xử lý)
            </button>
          </div>
        )}
      </div>

      {/* Cards 4 nguồn */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 16 }}>
        {/* ITviec */}
        <div style={{ background: '#ffffff', border: '1px solid #e2e8f0', borderRadius: 12, padding: 16, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ margin: 0, fontSize: '1.05rem', color: '#b71c1c' }}>ITviec</h3>
          </div>
          <button
            disabled={isRunning}
            onClick={() => onStart('itviet')}
            style={{ marginTop: 16, width: '100%', background: '#f8fafc', border: '1px solid #cbd5e9', borderRadius: 8, padding: '8px', fontWeight: 600, color: '#1e293b' }}
          >
            Craw ITviec
          </button>
        </div>

        {/* TopCV */}
        <div style={{ background: '#ffffff', border: '1px solid #e2e8f0', borderRadius: 12, padding: 16, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '1.05rem', color: '#137333' }}>TopCV</h3>
            </div>

          </div>
          <button
            disabled={isRunning}
            onClick={() => onStart('topcv')}
            style={{ marginTop: 16, width: '100%', background: '#f8fafc', border: '1px solid #cbd5e9', borderRadius: 8, padding: '8px', fontWeight: 600, color: '#1e293b' }}
          >
            Craw TopCV
          </button>
        </div>

        {/* VietnamWorks */}
        <div style={{ background: '#ffffff', border: '1px solid #e2e8f0', borderRadius: 12, padding: 16, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '1.05rem', color: '#1a73e8' }}>VietnamWorks</h3>
            </div>

          </div>
          <button
            disabled={isRunning}
            onClick={() => onStart('vnwork')}
            style={{ marginTop: 16, width: '100%', background: '#f8fafc', border: '1px solid #cbd5e9', borderRadius: 8, padding: '8px', fontWeight: 600, color: '#1e293b' }}
          >
            Craw VietnamWorks
          </button>
        </div>

        {/* Tiền xử lý */}
        <div style={{ background: '#ffffff', border: '1px solid #e2e8f0', borderRadius: 12, padding: 16, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '1.05rem', color: '#6b21a8' }}>Tiền Xử Lý Dữ Liệu</h3>
            </div>

          </div>
          <button
            disabled={isRunning}
            onClick={() => onStart('preprocessing')}
            style={{ marginTop: 16, width: '100%', background: '#f8fafc', border: '1px solid #cbd5e9', borderRadius: 8, padding: '8px', fontWeight: 600, color: '#1e293b' }}
          >
            Chạy Tiền Xử Lý
          </button>
        </div>
      </div>
    </section >
  )
}

