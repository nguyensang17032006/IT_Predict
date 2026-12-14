import os, io, csv, threading, uuid, copy
from pathlib import Path
from flask import Blueprint, request, jsonify
from .engine import ROOT, gap, detect, skills, load_resources, curriculum_plan, curriculum_topics, order, reschedule


def create_roadmap_routes(jobs_path):
    bp=Blueprint('roadmap',__name__,url_prefix='/api/roadmap')
    def job(url):
        with Path(jobs_path).open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if r.get('url')==url and r.get('status')=='active':return r
        raise ValueError('Tin tuyển dụng không còn khả dụng')
    def body():
        p=request.get_json(silent=True)
        if not isinstance(p,dict):raise ValueError('Invalid JSON')
        if not isinstance(p.get('known'),list) or len(p['known'])>300:raise ValueError('Invalid skills')
        return p
    @bp.post('/gap')
    def analyze():
        p=body();return jsonify(gap(job(p.get('url')),p['known']))
    @bp.post('/cv')
    def cv():
        f=request.files.get('cv')
        if not f:raise ValueError('Missing CV')
        raw=f.read(5*1024*1024+1)
        if len(raw)>5*1024*1024:raise ValueError('CV tối đa 5 MB')
        try:
            if f.filename.lower().endswith('.pdf'):
                import fitz
                with fitz.open(stream=raw,filetype='pdf') as d:
                    if len(d)>30:raise ValueError('CV tối đa 30 trang')
                    text=' '.join(p.get_text() for p in d)
            elif f.filename.lower().endswith('.docx'):
                import zipfile
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    if sum(x.file_size for x in z.infolist())>30*1024*1024:raise ValueError('CV quá lớn')
                from docx import Document
                d=Document(io.BytesIO(raw));text=' '.join([p.text for p in d.paragraphs]+[c.text for t in d.tables for r in t.rows for c in r.cells])
            else:raise ValueError('Chỉ hỗ trợ PDF/DOCX')
        except Exception as e:raise ValueError('Không đọc được CV PDF/DOCX') from e
        return jsonify(skills=sorted(detect(text)),warning='Xác nhận kỹ năng; CV scan không hỗ trợ OCR.')
    tasks={}
    task_lock=threading.Lock()
    @bp.get('/generation/<task_id>')
    def generation(task_id):
        with task_lock:
            item=tasks.get(task_id)
            return jsonify(copy.deepcopy(item)) if item else (jsonify(error='Không tìm thấy phiên tạo lộ trình'),404)
    def selection_scope(p):
        g=gap(job(p.get('url')),p['known'])
        known=skills(p['known'])
        requested=p.get('selected_skills',g['missing'])
        if not isinstance(requested,list) or any(not isinstance(s,str) or s not in g['required'] for s in requested):
            raise ValueError('Invalid selected skills')
        target=set(requested);known-=target
        return g,known,target
    @bp.post('/topics')
    def topics():
        p=body();g,known,target=selection_scope(p)
        from .on_demand import replenish_curriculum
        replenish_curriculum(target,known)
        return jsonify(skills=[dict(skill=s,topics=[dict(id=s+':'+t['topic_id'],chapter=t['chapter'],topic=t['topic_name']) for t in curriculum_topics(s)]) for s in order(target,known)])
    @bp.post('/generate')
    def generate():
        p=body();g,known,target=selection_scope(p)
        selected=p.get('selected_topic_ids')
        if selected is not None:
            if not isinstance(selected,list) or not selected or any(not isinstance(x,str) for x in selected):raise ValueError('Chọn ít nhất một bài học')
            valid={s+':'+t['topic_id'] for s in order(target,known) for t in curriculum_topics(s)}
            if not set(selected)<=valid:raise ValueError('Danh sách bài học đã thay đổi, vui lòng chọn lại')
            selected=set(selected)
        if not target:return jsonify(phases=[],unplanned=[],total_hours=0,budget_hours=0,note='Không có kỹ năng thiếu được nhận diện.',generator='deterministic')
        path=os.getenv('ROADMAP_ARTICLE_STATE_PATH',str(ROOT/'learning_data/processed/articles/state.json'))
        prefs=p.get('preferences') or {}
        prefs['language']='both'

        from .content_search import attach
        from .retrieval import enrich
        task_id=uuid.uuid4().hex
        with task_lock:
            if any(not t['done'] for t in tasks.values()):return jsonify(error='Đang có lộ trình được xử lý, vui lòng thử lại sau.'),409
            while len(tasks)>=20:tasks.pop(next(iter(tasks)))
            tasks[task_id]=dict(result=None,done=False,progress='Đang truy xuất kiến thức')
        def progress(message):
            with task_lock:tasks[task_id]['progress']=message
        def worker():
            try:
                from .on_demand import replenish_curriculum, replenish_content
                progress("Đang kiểm tra chương trình học")
                replenish_curriculum(target,known)
                plan=curriculum_plan(target,known,prefs,[],{},selected)
                rows=load_resources(path)
                result=attach(plan,rows)
                rows,changed=replenish_content(path,result,rows,progress)
                if changed:
                    print("[ON-DEMAND] Re-running RAG",flush=True)
                    result=attach(result,rows)
                progress('Đang phân tích bằng LLM')
                result=enrich(result,target_role=g.get('title'),known=known,rows=rows,progress=progress)
                result=reschedule(result)
                for w in result['schedule']:
                    for l in w['lessons']:l.pop('retrieved_knowledge',None)
                with task_lock:tasks[task_id].update(result=result,done=True,progress='Hoàn tất')
            except Exception as e:
                print('[ROADMAP] Failed:',type(e).__name__,flush=True)
                with task_lock:tasks[task_id].update(done=True,error='Không thể tạo lộ trình: '+type(e).__name__)
        threading.Thread(target=worker,daemon=True).start()
        return jsonify(generation_id=task_id,phases=[],schedule=[]),202
    @bp.errorhandler(ValueError)
    def invalid(e):return jsonify(error=str(e)),400
    @bp.errorhandler(FileNotFoundError)
    def missing(e):return jsonify(error='Chưa có dataset. Chạy pipeline trước.'),503
    return bp
