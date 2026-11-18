/**
 * MODEL LAYER: Data Access & API Communication
 */

async function request(url, options = {}) {
  const res = await fetch(url, options)
  const contentType = res.headers.get('content-type') || ''
  if (!contentType.includes('application/json')) {
    throw new Error('Không thể kết nối đến máy chủ backend (Port 5000).')
  }
  const data = await res.json().catch(() => null)
  if (!data) {
    throw new Error('Phản hồi từ máy chủ không hợp lệ.')
  }
  return { ok: res.ok, data }
}

export const crawlerApi = {
  async getStatus() {
    return request('/api/admin/crawler/status')
  },

  async getFiles() {
    return request('/api/admin/crawler/files')
  },

  async start(source) {
    return request('/api/admin/crawler/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source }),
    })
  },

  async stop() {
    return request('/api/admin/crawler/stop', {
      method: 'POST',
    })
  },
}

