import { useState, useEffect, useRef, useCallback } from 'react'
import { crawlerApi } from '../services/crawlerApi'

/**
 * VIEWMODEL LAYER: Quản lý toàn bộ State, Business Logic và Polling của Admin Crawler
 */
export function useAdminCrawler() {
  const [status, setStatus] = useState({
    is_running: false,
    source: null,
    status: 'idle',
    current_step_index: 0,
    total_steps: 0,
    current_step_name: '',
    started_at: null,
    finished_at: null,
    error_message: null,
    logs: [],
  })

  const [filesSummary, setFilesSummary] = useState([])
  const [loadingFiles, setLoadingFiles] = useState(false)
  const [actionError, setActionError] = useState('')
  const [autoScroll, setAutoScroll] = useState(true)

  const logTerminalRef = useRef(null)

  // 1. Tải danh sách file
  const fetchFiles = useCallback(async () => {
    setLoadingFiles(true)
    try {
      const { ok, data } = await crawlerApi.getFiles()
      if (ok && data.files) {
        setFilesSummary(data.files)
      }
    } catch (err) {
      // Giảm nhiễu khi backend tắt
    } finally {
      setLoadingFiles(false)
    }
  }, [])

  // 2. Tải trạng thái crawler
  const fetchStatus = useCallback(async () => {
    try {
      const { ok, data } = await crawlerApi.getStatus()
      if (ok) {
        setStatus(data)
      }
    } catch (err) {
      // Offline fallback
    }
  }, [])

  // 3. Khởi chạy pipeline
  const startCrawl = async (sourceKey) => {
    setActionError('')
    try {
      const { ok, data } = await crawlerApi.start(sourceKey)
      if (!ok || !data.success) {
        setActionError(data.error || 'Không thể khởi động crawler.')
      } else {
        await fetchStatus()
      }
    } catch (err) {
      setActionError('Lỗi kết nối máy chủ: ' + err.message)
    }
  }

  // 4. Dừng pipeline
  const stopCrawl = async () => {
    if (!window.confirm('Bạn có chắc muốn dừng tiến trình crawler?')) return
    setActionError('')
    try {
      const { ok, data } = await crawlerApi.stop()
      if (!ok || !data.success) {
        setActionError(data.error || 'Không thể dừng crawler.')
      } else {
        await fetchStatus()
      }
    } catch (err) {
      setActionError('Lỗi kết nối máy chủ: ' + err.message)
    }
  }

  // 5. Xóa logs trên UI
  const clearLogs = () => {
    setStatus((prev) => ({ ...prev, logs: [] }))
  }

  // Polling chu kỳ 2s
  useEffect(() => {
    fetchFiles()
    fetchStatus()

    const interval = setInterval(() => {
      fetchStatus()
    }, 2000)

    return () => clearInterval(interval)
  }, [fetchFiles, fetchStatus])

  // Tự động tải lại file khi trạng thái hoàn thành
  useEffect(() => {
    if (status.status === 'success' || status.status === 'error') {
      fetchFiles()
    }
  }, [status.status, fetchFiles])

  // Tự động cuộn terminal log
  useEffect(() => {
    if (autoScroll && logTerminalRef.current) {
      logTerminalRef.current.scrollTop = logTerminalRef.current.scrollHeight
    }
  }, [status.logs, autoScroll])

  const progressPercent = status.total_steps > 0
    ? Math.round((status.current_step_index / status.total_steps) * 100)
    : 0

  return {
    status,
    filesSummary,
    loadingFiles,
    actionError,
    setActionError,
    autoScroll,
    setAutoScroll,
    progressPercent,
    logTerminalRef,
    startCrawl,
    stopCrawl,
    fetchFiles,
    clearLogs,
  }
}

