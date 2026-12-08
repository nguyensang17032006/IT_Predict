import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import AdminRoute from './components/AdminRoute'
import PredictPage from './pages/PredictPage'
import LoginPage from './pages/LoginPage'
import AdminPage from './pages/AdminPage'
import { AnalyzePage, SetupPage, ResultPage, SavedPage, SavedDetailPage } from './pages/RoadmapPages'
import './App.css'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LoginPage />} />
          <Route path="/predict" element={<PredictPage />} />
          <Route path="/roadmap/analyze" element={<AnalyzePage />} />
          <Route path="/roadmap/setup" element={<SetupPage />} />
          <Route path="/roadmap/result" element={<ResultPage />} />
          <Route path="/roadmaps" element={<SavedPage />} />
          <Route path="/roadmaps/:id" element={<SavedDetailPage />} />
          <Route
            path="/admin"
            element={
              <AdminRoute>
                <AdminPage />
              </AdminRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
