import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

/**
 * Bảo vệ route chỉ dành cho admin.
 * - Đang tải session → hiện loading
 * - Chưa đăng nhập → chuyển đến /login
 * - Đã đăng nhập nhưng không phải admin → báo lỗi 403
 * - Admin → cho vào
 */
export default function AdminRoute({ children }) {
  const { session, isAdmin, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <p>Đang kiểm tra quyền truy cập…</p>
      </div>
    )
  }

  if (!session) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (!isAdmin) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', gap: '1rem' }}>
        <h2>Không có quyền truy cập</h2>
        <p>Trang này chỉ dành cho quản trị viên.</p>
        <a href="/">← Về trang chủ</a>
      </div>
    )
  }

  return children
}

