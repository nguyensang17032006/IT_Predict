import { useState, useEffect } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../services/api'
import '../components/RoadmapPanel.css'
const post = (path, data) => api('/api/roadmap/' + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) })
const initial = { hours: 2, days: 5, weeks: 12, language: 'both' }
function Frame({ title, children }) { return <div className="career-app"><header className="topbar"><nav className="roadmap-nav"><Link to="/predict">Dữ liệu tuyển dụng IT</Link><Link to="/roadmaps">Lộ trình học tập</Link><Link to="/admin">Quản trị</Link></nav></header><main className="shell roadmap-screen"><h1>{title}</h1>{children}</main></div> }
function Missing() { return <Frame title="Chưa có dữ liệu"><p>Hãy chọn một tin tuyển dụng để bắt đầu.</p><Link to="/predict">Quay lại tìm việc</Link></Frame> }
function useTask() { const [busy, setBusy] = useState(false), [error, setError] = useState(''); async function run(fn) { setBusy(true); setError(''); try { await fn() } catch (e) { setError(e.message) } finally { setBusy(false) } } return { busy, error, run } }
function Feedback({ task }) { return <>{task.busy && <p role="status">Đang xử lý…</p>}{task.error && <p className="notice" role="alert">{task.error}</p>}</> }
export function AnalyzePage() {
    const { state } = useLocation(), nav = useNavigate(), task = useTask(), job = state?.job;
    const [known, setKnown] = useState(state?.known?.join('; ') || state?.profileSkills?.join('; ') || job?.matched_skills || '');
    const [gap, setGap] = useState(state?.gap || null);
    const list = () => known.split(';').map(s => s.trim()).filter(Boolean);
    async function analyze(skills) {
        const data = await post('gap', { url: job.url, known: skills });
        setGap(data);
    }
    if (!job) return <Missing />;
    return <Frame title="Phân tích mức độ phù hợp"><Link to="/predict">← Tìm việc</Link>
        <section className="panel roadmap-body"><h2>{job.title}</h2><p>{job.company}</p>
            <label>Kỹ năng đã có <textarea disabled={task.busy} value={known} onChange={e => { setKnown(e.target.value); setGap(null) }} /></label>
            <button className="primary" disabled={task.busy} onClick={() => task.run(() => analyze(list()))}>Phân tích hồ sơ</button>
            <Feedback task={task} />
            {gap && <><h2>{gap.coverage === null ? 'Chưa xác định' : Math.round(gap.coverage * 100) + '% kỹ năng khớp'}</h2>
                <p>Đã có: {gap.matched.join(', ') || '—'}</p>
                {(gap.missing || []).map(skill => <button key={skill} disabled={task.busy} onClick={() => task.run(async () => {
                    const next = [...new Set([...list(), skill])];
                    setKnown(next.join('; '));
                    await analyze(next);
                })}>Tôi đã biết {skill} (phân tích lại)</button>)}
                <button className="primary" disabled={task.busy || !(gap.missing || []).length} onClick={() => nav('/roadmap/setup', { state: { job, known: list(), gap, selectedSkills: gap.missing || [] } })}>Bước tiếp theo →</button></>}
            <a href={job.url} target="_blank" rel="noopener noreferrer">Xem tin tuyển dụng gốc ↗</a></section></Frame>
}
export function SetupPage() {
    const { state } = useLocation(), nav = useNavigate(), task = useTask();
    const [step, setStep] = useState(1), [tree, setTree] = useState([]), [selected, setSelected] = useState([]), [treeLoading, setTreeLoading] = useState(true), [treeError, setTreeError] = useState('');
    const selectedSkills = state?.selectedSkills || state?.gap?.missing || [];
    const [prefs, setPrefs] = useState(initial), [generationId, setGenerationId] = useState(null), [pollError, setPollError] = useState('');
    const busy = task.busy || Boolean(generationId);
    useEffect(() => {
        if (!state?.job || !state?.gap) return;
        let active = true;
        setTreeLoading(true); setTreeError('');
        post('topics', { url: state.job.url, known: state.known, selected_skills: state.selectedSkills || state.gap.missing || [] })
            .then(data => { if (active) { setTree(data.skills); setSelected(data.skills.flatMap(s => s.topics.map(t => t.id))); } })
            .catch(e => { if (active) setTreeError(e.message) })
            .finally(() => { if (active) setTreeLoading(false) });
        return () => { active = false };
    }, [state]);
    useEffect(() => {
        if (!generationId) return;
        let active = true, timer;
        async function poll() {
            try {
                const data = await api('/api/roadmap/generation/' + generationId);
                if (!active) return;
                if (data.done) { setGenerationId(null); if (data.error || !data.result) { setPollError(data.error || 'Không nhận được lộ trình.'); return; } nav('/roadmap/result', { state: { job: state.job, result: data.result } }); return; }
                setPollError(''); timer = setTimeout(poll, 2000);
            } catch (e) { if (active) { setPollError(e.message); timer = setTimeout(poll, 3000); } }
        }
        poll(); return () => { active = false; clearTimeout(timer) };
    }, [generationId, nav, state]);
    if (!state?.job || !state?.gap) return <Missing />;
    const toggle = (ids, checked) => setSelected(old => checked ? [...new Set([...old, ...ids])] : old.filter(id => !ids.includes(id)));
    const check = (ids, label) => <input aria-label={label} type="checkbox" checked={ids.length > 0 && ids.every(id => selected.includes(id))} ref={el => { if (el) el.indeterminate = ids.some(id => selected.includes(id)) && !ids.every(id => selected.includes(id)) }} onChange={e => toggle(ids, e.target.checked)} onClick={e => e.stopPropagation()} disabled={busy || !ids.length} />;
    const change = (k, v) => setPrefs(p => ({ ...p, [k]: v }));
    return <Frame title={step === 1 ? 'Chọn kiến thức cần học' : 'Thiết lập lộ trình học tập'}>
        {step === 1 ? <Link to="/roadmap/analyze" state={state}>← Phân tích hồ sơ</Link> : <button type="button" className="roadmap-back" disabled={busy} onClick={() => setStep(1)}>← Chọn lại kiến thức</button>}
        <form className="panel roadmap-body" onSubmit={e => {
            e.preventDefault(); if (busy || !selected.length || treeLoading || treeError) return; if (step === 1) { setStep(2); return; } setPollError(''); task.run(async () => {
                const result = await post('generate', { url: state.job.url, known: state.known, preferences: prefs, selected_skills: selectedSkills, selected_topic_ids: selected }); if (result.generation_id) setGenerationId(result.generation_id); else nav('/roadmap/result', { state: { job: state.job, result } })
            })
        }}>
            <h2>{state.job.title}</h2>
            {step === 1 ? <><p>Bỏ chọn những kiến thức bạn đã biết.</p>
                {treeLoading && <p role="status"><span className="topic-spinner" /> Đang tải chương trình học…</p>}
                {treeError && <p role="alert" className="notice">{treeError}</p>}
                <div className="roadmap-tree">{tree.map(s => <details key={s.skill} className="roadmap-tree-skill"><summary>{check(s.topics.map(t => t.id), s.skill)} <strong>{s.skill}</strong> <span>({s.topics.filter(t => selected.includes(t.id)).length}/{s.topics.length})</span></summary>{!s.topics.length && <p>Chưa có chương trình học.</p>}{[...new Set(s.topics.map(t => t.chapter))].map(c => <details key={c} className="roadmap-tree-chapter"><summary>{check(s.topics.filter(t => t.chapter === c).map(t => t.id), c)} {c}</summary>{s.topics.filter(t => t.chapter === c).map(t => <label key={t.id} className="roadmap-tree-topic">{check([t.id], t.topic)} <span>{t.topic}</span></label>)}</details>)}</details>)}</div>
                <p>{selected.length} bài cần học</p></> : <><div className="roadmap-fields">{[['hours', 'Giờ/ngày', 1, 8], ['days', 'Ngày/tuần', 1, 7], ['weeks', 'Số tuần', 1, 52]].map(([k, l, min, max]) => <label key={k}>{l}<input required disabled={busy} type="number" min={min} max={max} value={prefs[k]} onChange={e => change(k, Number(e.target.value))} /></label>)}</div><p>Quỹ thời gian: {prefs.hours * prefs.days * prefs.weeks} giờ</p></>}
            <button className="primary" disabled={busy || treeLoading || Boolean(treeError) || !selected.length}>{busy ? 'Đang xử lý…' : step === 1 ? 'Bước tiếp theo →' : 'Tạo lộ trình học tập'}</button>
            {busy && <p role="status"><span className="topic-spinner" aria-hidden="true" /> Đang tạo lộ trình học tập…</p>}{task.error && <p role="alert" className="notice">{task.error}</p>}{pollError && <p role="alert" className="notice">{pollError}</p>}</form></Frame>
}
const STORAGE_KEY = 'careerpredict.roadmaps.v2.guest';
function useStorage() {
    const [rows, setRows] = useState([]), [busy, setBusy] = useState(true), [error, setError] = useState('');
    const read = () => JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const write = next => { localStorage.setItem(STORAGE_KEY, JSON.stringify(next)); setRows(next) };
    useEffect(() => { try { setRows(read()) } catch (e) { setError('Không tải được lộ trình: ' + e.message) } finally { setBusy(false) } }, []);
    async function save(title, result) { const id = globalThis.crypto?.randomUUID?.() || String(Date.now()); write([{ id, title, result, createdAt: new Date().toISOString() }, ...read()]); return id }
    async function remove(id) { write(read().filter(r => r.id !== id)) }
    async function update(id, result) { const current = read(); if (!current.some(r => r.id === id)) throw new Error('Không tìm thấy lộ trình'); write(current.map(r => r.id === id ? { ...r, result } : r)) }
    return { rows, save, remove, update, loading: busy, error }
}
function LegacyPlanView({ result }) { const [opened, setOpened] = useState([1]); const weeks = result.schedule || []; const fmt = h => `${Math.round(h * 60)} phút`; return <><section className="panel roadmap-body"><h2>{Number(result.total_hours).toFixed(1)}/{Number(result.budget_hours).toFixed(1)} giờ</h2><p>{result.weeks || 0} tuần · {result.daily_hours || '—'} giờ/ngày</p></section>{weeks.length > 0 ? <><button onClick={() => setOpened(opened.length === weeks.length ? [] : weeks.map(w => w.week))}>{opened.length === weeks.length ? 'Thu gọn tất cả' : 'Mở rộng tất cả'}</button>{weeks.map(w => <article key={w.week} className="panel roadmap-phase"><button className="week-toggle" aria-expanded={opened.includes(w.week)} onClick={() => setOpened(old => old.includes(w.week) ? old.filter(x => x !== w.week) : [...old, w.week])}><strong>Tuần {w.week} — {Number(w.hours).toFixed(1)} giờ</strong><span>{opened.includes(w.week) ? '⌃' : '⌄'}</span></button>{opened.includes(w.week) && w.days.filter(d => d.hours > 0).map(d => <section key={d.day} className="roadmap-day"><h3>Ngày {d.day} · {fmt(d.hours)}</h3>{!d.items.length && <p>Nghỉ / dự phòng</p>}{d.items.map((r, i) => <div className="roadmap-resource" key={i}><strong>{r.skill} · {r.kind === 'study' ? 'Học' : 'Thực hành'}</strong>{r.kind === 'study' ? <p><a href={r.url} target="_blank" rel="noopener noreferrer">{r.title}</a></p> : <p>{r.title}</p>}<p>{fmt(r.hours)}</p>{r.topics && <p>{r.topics.join(', ')}</p>}</div>)}</section>)}</article>)}</> : result.phases.filter(p => p.status === 'planned').map(p => <article className="panel roadmap-phase" key={p.skill}><h2>{p.skill} — {Number(p.hours).toFixed(1)} giờ</h2>{p.resources.map(r => <p key={r.resource_id}><a href={r.url}>{r.title}</a> · {fmt(r.hours)}</p>)}<p>{p.practice}</p></article>)}{result.phases.filter(p => p.uncovered_topics?.length).map(p => <p key={p.skill}>Chủ đề chưa có tài nguyên phù hợp ({p.skill}): {p.uncovered_topics.join(', ')}</p>)}{result.unplanned.length > 0 && <p className="notice">Kỹ năng chưa được phân bổ: {result.unplanned.join(', ')}</p>}</> }
function PlanView({ result, onProgress }) { return [2, 3].includes(result.schema_version) ? <CurriculumView result={result} onProgress={onProgress} /> : <LegacyPlanView result={result} /> }
function CurriculumView({ result, onProgress }) {
    const [opened, setOpened] = useState([1]), [saving, setSaving] = useState(false), [progressError, setProgressError] = useState('');
    const weeks = (result.schedule || []).filter(w => w.lessons?.length || w.days?.length), lessons = weeks.flatMap(w => w.lessons), fmt = h => `${Math.round(h * 60)} phút`;
    const done = (result.completed_ids || []).filter(id => lessons.some(l => l.id === id));
    const toggle = async id => { if (saving || !onProgress) return; setSaving(true); setProgressError(''); try { await onProgress({ ...result, completed_ids: done.includes(id) ? done.filter(x => x !== id) : [...done, id] }); } catch (e) { setProgressError(e.message) } finally { setSaving(false) } };
    const byId = new Map(lessons.map(l => [l.id, l]));
    const weekIds = w => [...new Set(w.days?.length ? w.days.flatMap(d => d.sessions.map(s => s.lesson_id)) : w.lessons.map(l => l.id))];
    const renderGroup = (group, sessions = []) => group.map((l, i) => {
        const session = sessions[i];
        return <div key={l.id + ":" + (session?.offset_minutes || 0)}>{(i === 0 || group[i - 1].skill !== l.skill) && <h2 className="curriculum-skill">{l.skill}</h2>}{(i === 0 || group[i - 1].chapter !== l.chapter || group[i - 1].skill !== l.skill) && <h3 className="curriculum-chapter">{l.chapter}</h3>}<div className="curriculum-lesson"><input type="checkbox" aria-label={'Hoàn thành ' + l.topic} disabled={saving || !onProgress || (session && !session.final)} checked={done.includes(l.id)} onChange={() => toggle(l.id)} /><div><strong>{l.topic}</strong>{l.resource_status === 'searching' && <span className="topic-spinner" role="status" aria-label="Đang tìm tài liệu" />}{l.llm_objective && <p><strong>Mục tiêu:</strong> {l.llm_objective}</p>}{l.llm_practice && <p><strong>Thực hành:</strong> {l.llm_practice}</p>}{l.curriculum_source === 'curated_fallback' && <small>Chương trình bổ sung đề xuất</small>}<small>{session ? `${session.minutes} phút · Lý thuyết ${session.theory_minutes} phút · Thực hành ${session.practice_minutes} phút` : `${fmt(l.hours)} · Thực hành ${fmt(l.practice_hours)}`}</small>{session && !session.final && <small>Tiếp tục ở buổi sau; đánh dấu hoàn thành ở buổi cuối.</small>}{(l.resources?.length ? l.resources : (l.resource ? [l.resource] : [])).filter(r => r?.url).map(r => <div key={r.resource_id}><a href={r.url} target="_blank" rel="noopener noreferrer">Đọc: {r.title}</a></div>)}{!((l.resources?.length ? l.resources : (l.resource ? [l.resource] : [])).filter(r => r?.url)).length && <small style={{ color: "#b45309", fontWeight: 700 }}>Chưa có bài học phù hợp</small>}{l.llm_overlap_note && <small>Lưu ý trùng lặp: {l.llm_overlap_note}</small>}</div></div></div>;
    });
    return <><section className="panel roadmap-body"><h2>{Number(result.total_hours).toFixed(1)} giờ học dự kiến</h2><p>{result.weeks} tuần · {result.daily_hours} giờ/ngày · {result.days_per_week} ngày/tuần</p><p>{result.phases.map(p => p.skill).join(' → ')}</p>{result.phases.filter(p => p.practice).map(p => <p key={p.skill}><strong>{p.skill} — Gợi ý thực hành:</strong> {p.practice}</p>)}<p>Tiến độ: {done.length}/{lessons.length} bài · {lessons.length ? Math.round(done.length / lessons.length * 100) : 0}%</p><progress max={lessons.length || 1} value={done.length} />{progressError && <p role="alert">{progressError}</p>}{result.additional_weeks > 0 && <p className="notice">Đề xuất kéo dài từ {result.requested_weeks} lên {result.weeks} tuần (+{result.additional_weeks} tuần), giữ nguyên {result.daily_hours} giờ/ngày và {result.days_per_week} ngày/tuần.</p>}{result.unplanned?.length > 0 && <p className="notice">Chưa thể lập chương trình cho: {result.unplanned.join(', ')}. Thời gian đề xuất chưa bao gồm các kỹ năng này.</p>}</section><button onClick={() => setOpened(opened.length === weeks.length ? [] : weeks.map(w => w.week))}>{opened.length === weeks.length ? 'Thu gọn tất cả' : 'Mở rộng tất cả'}</button>{weeks.map(w => <article className="panel roadmap-phase" key={w.week}><button className="week-toggle" aria-expanded={opened.includes(w.week)} onClick={() => setOpened(old => old.includes(w.week) ? old.filter(x => x !== w.week) : [...old, w.week])}><span><strong>Tuần {w.week} — {Number(w.hours).toFixed(1)} giờ · {Math.round(weekIds(w).filter(id => done.includes(id)).length / (weekIds(w).length || 1) * 100)}%</strong><small className="week-skills">{[...new Set(weekIds(w).map(id => byId.get(id)?.skill).filter(Boolean))].join(' → ') || 'Chưa có bài học'}</small></span><span>{opened.includes(w.week) ? '⌃' : '⌄'}</span></button>{opened.includes(w.week) && w.learning_goal && <p><strong>Mục tiêu tuần:</strong> {w.learning_goal}</p>}{opened.includes(w.week) && (w.days?.length ? w.days.map(d => <section className="roadmap-day" key={d.day}><h3>Ngày {d.day} · {d.minutes} phút</h3>{renderGroup(d.sessions.map(s => byId.get(s.lesson_id)), d.sessions)}</section>) : renderGroup(w.lessons))}</article>)}</>
}

export function ResultPage() {
    const { state } = useLocation();
    const nav = useNavigate();
    const store = useStorage();
    const task = useTask();

    const [result, setResult] = useState(state?.result);
    const [pending, setPending] = useState(
        Boolean(state?.result?.generation_id)
    );
    const [pollError, setPollError] = useState('');
    const [progress, setProgress] = useState('Đang xử lý…');

    useEffect(() => {
        const id = state?.result?.generation_id;
        if (!id) return;

        let active = true;
        let timer;

        async function poll() {
            try {
                const data = await api(
                    '/api/roadmap/generation/' + id
                );

                if (!active) return;

                if (data.result) {
                    setResult(data.result);
                }

                setProgress(data.progress || 'Đang xử lý…');
                setPending(!data.done);
                setPollError(data.error || '');

                if (data.done && !data.result && !data.error) {
                    setPollError('Không nhận được lộ trình.');
                }

                if (!data.done) {
                    timer = setTimeout(poll, 1000);
                }
            } catch (e) {
                if (active) {
                    setPollError(e.message);
                    timer = setTimeout(poll, 3000);
                }
            }
        }

        poll();

        return () => {
            active = false;
            clearTimeout(timer);
        };
    }, [state?.result?.generation_id]);

    if (!result || !state?.job) return <Missing />;

    return (
        <Frame title="Lộ trình học tập của bạn">
            <h2>{state.job.title}</h2>

            {pending ? (
                <p role="status">{progress}</p>
            ) : result.schedule?.length > 0 ? (
                <PlanView
                    result={result}
                    onProgress={setResult}
                />
            ) : null}

            {pollError && (
                <p role="alert">{pollError}</p>
            )}

            {!pending && !pollError && (
                <button
                    className="primary"
                    disabled={store.loading || task.busy}
                    onClick={() =>
                        task.run(async () => {
                            const id = await store.save(
                                state.job.title,
                                result
                            );

                            nav('/roadmaps/' + id, {
                                replace: true
                            });
                        })
                    }
                >
                    Lưu lộ trình học tập
                </button>
            )}

            <Feedback task={task} />
        </Frame>
    );
}

function completion(result) { const ids = new Set((result.schedule || []).flatMap(w => (w.lessons || []).map(l => l.id))); return ids.size ? Math.round(100 * [...new Set(result.completed_ids || [])].filter(id => ids.has(id)).length / ids.size) : 0; }
export function SavedPage() { const store = useStorage(), task = useTask(); return <Frame title="Lộ trình học tập">{store.error && <p role="alert">{store.error}</p>}{store.loading ? <p>Đang tải…</p> : <div className="roadmap-body">{!store.rows.length && !store.error && <p>Chưa có lộ trình đã lưu.</p>}{store.rows.map(r => <article className="panel" key={r.id}><h2><Link to={'/roadmaps/' + r.id}>{r.title}</Link></h2><p>{new Date(r.createdAt).toLocaleDateString('vi-VN')} · {Number(r.result.total_hours).toFixed(1)} giờ</p><p>Tiến độ: {completion(r.result)}%</p><progress max={100} value={completion(r.result)} /><button disabled={task.busy} onClick={() => task.run(() => store.remove(r.id))}>Xóa</button></article>)}</div>}<Feedback task={task} /><Link to="/predict">Tìm việc và tạo lộ trình mới →</Link></Frame> }
export function SavedDetailPage() { const store = useStorage(), { id } = useParams(); const row = store.rows.find(r => r.id === id); return <Frame title={row?.title || 'Lộ trình học tập'}><Link to="/roadmaps">← Lộ trình đã lưu</Link>{store.error ? <p role="alert">{store.error}</p> : store.loading ? <p>Đang tải…</p> : row ? <PlanView result={row.result} onProgress={next => store.update(id, next)} /> : <p>Không tìm thấy lộ trình.</p>}</Frame> }
