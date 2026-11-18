export default function SystemHealthHeader({ status }) {
  const isPipelineOnline = status.status !== 'offline'

  return (
    <section className="panel" style={{ marginBottom: 24, background: '#f8fafc', border: '1px solid #cbd5e9' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div>
          <span className="eyebrow" style={{ color: '#2563eb' }}>KIẾN TRÚC HỆ THỐNG ĐỘC LẬP</span>
          <h3 style={{ margin: '4px 0', fontSize: '1.05rem' }}>Trạng Thái Các Dịch Vụ</h3>
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          <div style={{ padding: '6px 12px', borderRadius: 8, background: '#fff', border: '1px solid #e2e8f0', fontSize: '0.82rem' }}>
            <span style={{ color: '#16a34a', fontWeight: 'bold' }}>● Online</span> Web Monolith (Port 5000)
          </div>
          <div style={{ padding: '6px 12px', borderRadius: 8, background: '#fff', border: '1px solid #e2e8f0', fontSize: '0.82rem' }}>
            {isPipelineOnline ? (
              <span style={{ color: '#16a34a', fontWeight: 'bold' }}>● Sẵn sàng</span>
            ) : (
              <span style={{ color: '#dc2626', fontWeight: 'bold' }}>○ Offline</span>
            )}{' '}
            Pipeline Service (Port 8000)
          </div>
          <div style={{ padding: '6px 12px', borderRadius: 8, background: '#fff', border: '1px solid #e2e8f0', fontSize: '0.82rem' }}>
            <span style={{ color: '#16a34a', fontWeight: 'bold' }}>● Sẵn sàng</span> Local CSV Datasets
          </div>
        </div>
      </div>
      {!isPipelineOnline && (
        <div style={{ marginTop: 12, padding: '8px 12px', background: '#fef2f2', border: '1px solid #fecaca', borderRadius: 6, fontSize: '0.84rem', color: '#991b1b' }}>
          💡 <strong>Lưu ý:</strong> Dịch vụ Pipeline (cổng 8000) chưa được bật. Hãy chạy: <code>docker-compose up -d</code> để khởi động dịch vụ.
        </div>
      )}
    </section>
  )
}

