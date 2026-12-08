import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import JobCard from '../components/JobCard'
import { salary } from '../utils/salary'
const fields = [
  ['job_role_std', 'Vị trí công việc'],
  ['location_std', 'Địa điểm'],
  ['level_std', 'Cấp bậc'],
  ['work_type_std', 'Loại công việc'],
]
const typeLabels = { Onsite: 'Tại văn phòng', Hybrid: 'Kết hợp', Remote: 'Từ xa' }

export default function PredictPage() {
  const [options, setOptions] = useState(null)
  const [optionsError, setOptionsError] = useState('')
  const [retry, setRetry] = useState(0)
  const [form, setForm] = useState({
    job_role_std: '', location_std: '', level_std: '', work_type_std: '',
    experience_years: '', desired_salary_million: '', job_location_types: [], skills: [],
  })
  const [cvBusy, setCvBusy] = useState(false)
  const [cvMessage, setCvMessage] = useState('')
  const [cvError, setCvError] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [submittedSkills, setSubmittedSkills] = useState([])
  const change = (name, value) => setForm((current) => ({ ...current, [name]: value }))

  useEffect(() => {
    const controller = new AbortController()
    api('/api/options', { signal: controller.signal })
      .then(setOptions)
      .catch((err) => { if (err.name !== 'AbortError') setOptionsError(err.message) })
    return () => controller.abort()
  }, [retry])

  async function uploadCV(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file || cvBusy || pending) return
    setCvError(''); setCvMessage(''); setCvBusy(true)
    try {
      if (!/\.(pdf|docx)$/i.test(file.name) || file.size > 5 * 1024 * 1024)
        throw new Error('Chỉ hỗ trợ PDF/DOCX tối đa 5 MB.')
      const data = new FormData()
      data.append('cv', file)
      const { profile } = await api('/api/cv/parse', { method: 'POST', body: data })
      setForm(current => ({ ...current, ...profile,
        skills: [...new Set([...current.skills, ...(profile.skills || [])])],
      }))
      setResult(null)
      setCvMessage(Object.keys(profile).length ? 'Đã điền thông tin từ CV. Kiểm tra và bổ sung các trường còn thiếu.' : 'Không nhận diện được thông tin phù hợp. Vui lòng điền tay.')
    } catch (err) { setCvError(err.message) }
    finally { setCvBusy(false) }
  }

  async function submit(event) {
    event.preventDefault()
    if (pending || cvBusy) return
    setError('')
    setResult(null)
    if (!form.skills.length || !form.job_location_types.length) {
      setError('Chọn ít nhất một kỹ năng và một hình thức làm việc.')
      return
    }
    const payload = { ...form, experience_years: Number(form.experience_years) }
    if (form.desired_salary_million === '') delete payload.desired_salary_million
    else payload.desired_salary_million = Number(form.desired_salary_million)
    setSubmittedSkills([...payload.skills])
    setPending(true)
    try {
      setResult(await api('/api/predict', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }))
    } catch (err) {
      setError(err.message)
    } finally {
      setPending(false)
    }
  }

  return (
    <div className="career-app">
      <header className="topbar">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <span className="top-note">Dữ liệu tuyển dụng IT</span>
          <Link to="/roadmaps" className="roadmap-nav-link">Lộ trình học tập</Link>
          <Link
            to="/admin"
            style={{
              textDecoration: 'none',
              fontSize: '0.86rem',
              fontWeight: 600,
              padding: '6px 12px',
              borderRadius: 8,
              background: '#f4f6ff',
              border: '1px solid #cbd5e9',
              color: '#263a95'
            }}
          >
            Quản trị
          </Link>
        </div>
      </header>
      <main className="shell">
        <section className="intro">
          <h1>Dự đoán lương & tìm việc IT</h1>
        </section>
        {optionsError && (
          <div className="notice" role="alert">{optionsError}{' '}
            <button type="button" onClick={() => { setOptionsError(''); setRetry(retry + 1) }}>Thử lại</button>
          </div>
        )}
        <div className="layout">
          <section className="panel">
            <h2>Hồ sơ ứng viên</h2>
            <p className="muted">Chọn thông tin dùng để dự đoán và lọc việc làm.</p>
            <div className="cv-upload">
              <label htmlFor="candidate-cv">Tải lên CV (tùy chọn)</label>
              <input id="candidate-cv" type="file" accept=".pdf,.docx" disabled={!options || pending || cvBusy} onChange={uploadCV} />
              <p className="muted">PDF/DOCX tối đa 5 MB. Tự động điền hồ sơ từ CV.</p>
              {cvBusy && <p role="status">Đang đọc CV…</p>}
              {cvMessage && <p role="status">{cvMessage}</p>}
              {cvError && <p className="notice" role="alert">{cvError}</p>}
            </div>
            <form onSubmit={submit}>
              <fieldset disabled={!options || pending || cvBusy}>
                <div className="form-grid">
                  {fields.map(([key, label]) => (
                    <label key={key}>{label}
                      <select required value={form[key]} onChange={(event) => change(key, event.target.value)}>
                        <option value="">Chọn {label.toLowerCase()}</option>
                        {(options?.categories[key] || []).map((item) => <option key={item}>{item}</option>)}
                      </select>
                    </label>
                  ))}
                  <label>Kinh nghiệm (năm)
                    <input type="number" min="0" step="any" required placeholder="VD 2" value={form.experience_years}
                      onChange={(event) => change('experience_years', event.target.value)} />
                  </label>
                  <label>Lương mong muốn (triệu/tháng)
                    <input type="number" min="0.1" step="any" placeholder="Tùy chọn" value={form.desired_salary_million}
                      onChange={(event) => change('desired_salary_million', event.target.value)} />
                  </label>
                </div>
                <div className="field-group">
                  <p className="field-label">Hình thức làm việc</p>
                  <div className="check-list">
                    {(options?.location_types || []).map((item) => (
                      <label key={item}>
                        <input type="checkbox" checked={form.job_location_types.includes(item)}
                          onChange={(event) => change('job_location_types', event.target.checked
                            ? [...form.job_location_types, item] : form.job_location_types.filter((x) => x !== item))} />
                        {typeLabels[item] || item}
                      </label>
                    ))}
                  </div>
                </div>
                <div className="field-group">
                  <label>Kỹ năng
                    <select value="" onChange={(event) => {
                      if (event.target.value) change('skills', [...form.skills, event.target.value])
                    }}>
                      <option value="">Thêm kỹ năng</option>
                      {(options?.skills || []).filter((item) => !form.skills.includes(item))
                        .map((item) => <option key={item}>{item}</option>)}
                    </select>
                  </label>
                  <div className="chips">
                    {form.skills.map((item) => (
                      <button key={item} type="button" aria-label={`Bỏ kỹ năng ${item}`}
                        onClick={() => change('skills', form.skills.filter((x) => x !== item))}>{item} ×</button>
                    ))}
                  </div>
                </div>
                <button className="primary" type="submit">{pending ? 'Đang dự đoán…' : 'Dự đoán và tìm việc →'}</button>
              </fieldset>
            </form>
            {error && <p className="notice" role="alert">{error}</p>}
            {!options && !optionsError && <p className="muted" role="status">Đang tải dữ liệu từ Flask…</p>}
          </section>

          <section className="results" aria-live="polite">
            <div className="estimate">
              <p className="eyebrow">LƯƠNG ƯỚC TÍNH</p>
              <strong>{result ? salary(result.estimated_salary_million) : '—'}</strong>
              <span> triệu VND/tháng</span>
              <p>{result ? `Mốc so khớp việc làm: ${salary(result.target_salary_million)} triệu/tháng` : 'Kết quả sẽ hiện sau khi gửi hồ sơ.'}</p>
            </div>
            <div className="results-title">
              <h2>Việc làm phù hợp</h2>
              {result && <span className="pill">{result.jobs.length} tin</span>}
            </div>
            {pending && <p className="muted">Đang đối chiếu kỹ năng và mức lương…</p>}
            {!pending && !result && <p className="empty">Nhập hồ sơ để xem kỹ năng khớp và link tuyển dụng gốc.</p>}
            {result && !result.jobs.length && <p className="empty">Chưa tìm thấy tin đang tuyển phù hợp với hồ sơ và bộ lọc.</p>}
            {result?.jobs.map((job) => <JobCard key={job.url} job={job} profileSkills={submittedSkills} />)}
          </section>
        </div>
      </main>
    </div>
  )
}
