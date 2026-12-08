"""Local, conservative CV extraction; never sends personal data to an LLM."""
import io
import re
import zipfile
from .values import SKILLS


def read_cv(file):
    if not file or not file.filename:
        raise ValueError('Chưa chọn CV.')
    raw = file.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        raise ValueError('CV tối đa 5 MB.')
    try:
        if file.filename.lower().endswith('.pdf'):
            import fitz
            with fitz.open(stream=raw, filetype='pdf') as doc:
                if len(doc) > 30:
                    raise ValueError('CV tối đa 30 trang.')
                text = '\n'.join(p.get_text() for p in doc)
        elif file.filename.lower().endswith('.docx'):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if sum(x.file_size for x in z.infolist()) > 30 * 1024 * 1024:
                    raise ValueError('CV quá lớn.')
            from docx import Document
            doc = Document(io.BytesIO(raw))
            text = '\n'.join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
        else:
            raise ValueError('Chỉ hỗ trợ PDF/DOCX.')
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('Không đọc được CV PDF/DOCX.') from exc
    if not text.strip():
        raise ValueError('CV không có văn bản đọc được; chưa hỗ trợ OCR.')
    return text


def extract_profile(text, options):
    def has(value, source):
        return bool(re.search(r'(?<![\w])' + re.escape(value) + r'(?![\w])', source, re.I))
    def lines(pattern):
        return '\n'.join(m.group(1) for m in re.finditer(r'^\s*(?:' + pattern + r')\s*[:：]\s*([^\n]+)', text, re.I | re.M))
    def unique(values, source, aliases=None):
        aliases = aliases or {}
        found = [v for v in values if v not in ('Unknown', 'Other', 'Khác') and any(has(a, source) for a in [v, *aliases.get(v, [])])]
        return found[0] if len(found) == 1 else None
    cats = options['categories']
    profile = {}
    header = '\n'.join(text.splitlines()[:8])
    role = lines('desired position|target role|job title|position applied for|career objective|professional title|target position|position|vị trí ứng tuyển|vị trí mong muốn|chức danh') or header
    sources = {
        'job_role_std': (role, {'Fullstack Developer':['Full Stack Developer','Full-stack Developer','Full Stack Engineer','Full-stack Engineer'], 'Frontend Developer':['Front-end Developer','Front End Developer','Frontend Engineer','Front-end Engineer'], 'Backend Developer':['Back-end Developer','Back End Developer','Backend Engineer','Back-end Engineer'], 'QA/Tester':['QA Engineer','Software Tester']}),
        'location_std': (lines('address|location|based in|current location|residence|địa chỉ|địa điểm|nơi ở') or header, {'Hồ Chí Minh':['HCMC','Ho Chi Minh','TP.HCM','TP HCM','Ho Chi Minh City','Saigon','Sai Gon'], 'Hà Nội':['Hanoi','Ha Noi'], 'Đà Nẵng':['Da Nang']}),
        'level_std': (lines('level|seniority|career level|experience level|cấp bậc') or role, {}),
        'work_type_std': (lines('employment type|job type|preferred employment type|employment preference|loại công việc|hình thức tuyển dụng') or role, {'Full-time':['Full time','toàn thời gian'], 'Part-time':['Part time','bán thời gian'], 'Internship':['Intern','thực tập'], 'Contract':['hợp đồng']}),
    }
    for key, (source, aliases) in sources.items():
        value = unique(cats.get(key, []), source, aliases)
        if value is not None:
            profile[key] = value
    experience = re.findall(r'(\d+(?:[.,]\d+)?)\s*\+?\s*(?:years?\s+(?:of\s+)?(?:professional\s+|work\s+|relevant\s+|commercial\s+|hands-on\s+)?experience|năm\s+kinh nghiệm)', text, re.I)
    explicit = lines('experience years|years of experience|total experience|professional experience|work experience|số năm kinh nghiệm|kinh nghiệm')
    if re.fullmatch(r'\s*\d+(?:[.,]\d+)?\s*(?:years?|năm)?\s*', explicit, re.I):
        experience.append(re.search(r'\d+(?:[.,]\d+)?', explicit).group())
    nums = {float(x.replace(',', '.')) for x in experience}
    if len(nums) == 1 and 0 <= next(iter(nums)) <= 60:
        profile['experience_years'] = next(iter(nums))
    salary = lines('expected salary|desired salary|salary expectation|salary expectations|expected compensation|lương mong muốn|mức lương mong muốn')
    m = re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*(?:triệu|million|m)\s*(?:vnd|vnđ|đ)?\s*(?:/\s*(?:tháng|month)|per month)?\s*', salary, re.I)
    if m and float(m[1].replace(',', '.')) > 0:
        profile['desired_salary_million'] = float(m[1].replace(',', '.'))
    if 'desired_salary_million' not in profile:
        amount = re.fullmatch(r'\s*(?:VND\s*)?([0-9]{1,3}(?:[,. ][0-9]{3}){2}|[0-9]{7,9})\s*(?:VND|VNĐ)?\s*(?:/\s*(?:month|tháng)|per month)?\s*', salary, re.I)
        if amount and re.search(r'VND|VNĐ', salary, re.I):
            profile['desired_salary_million'] = int(re.sub(r'[^0-9]', '', amount[1])) / 1_000_000
    mode = lines('work preference|preferred work mode|work mode|work arrangement|preferred work arrangement|workplace preference|hình thức làm việc|hình thức làm việc mong muốn')
    modes = {'Onsite':['Onsite','On-site','tại văn phòng'], 'Hybrid':['Hybrid','kết hợp'], 'Remote':['Remote','từ xa']}
    selected = [v for v in options.get('location_types', []) if any(has(a, mode) for a in modes.get(v, [v]))]
    if selected:
        profile['job_location_types'] = selected
    aliases = {v[0]:v for v in SKILLS.values()}
    # Avoid treating React Native as React or SQL Server as generic SQL by itself.
    skill_text = text
    found = []
    for skill in sorted(options.get('skills', []), key=len, reverse=True):
        matches = aliases.get(skill, [skill])
        if any(has(a, skill_text) for a in matches):
            found.append(skill)
            for a in matches:
                skill_text = re.sub(r'(?<!\w)'+re.escape(a)+r'(?!\w)', ' ', skill_text, flags=re.I)
    if found:
        profile['skills'] = sorted(found)
    return profile
