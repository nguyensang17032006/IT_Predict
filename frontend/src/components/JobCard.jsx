import RoadmapPanel from './RoadmapPanel'
import { validSalary, salary } from '../utils/salary'

export default function JobCard({ job, profileSkills }) {
    const estimated = job.salary_value_source === 'estimated'
    const lo = job.salary_min_million
    const hi = job.salary_max_million
    let display = 'Chưa có mức lương'
    if (estimated) display = `${salary(job.salary_effective_million)} triệu/tháng`
    else if (validSalary(lo) && validSalary(hi)) display = lo === hi
        ? `${salary(lo)} triệu/tháng` : `${salary(lo)}–${salary(hi)} triệu/tháng`
    else if (validSalary(lo)) display = `Từ ${salary(lo)} triệu/tháng`
    else if (validSalary(hi)) display = `Tối đa ${salary(hi)} triệu/tháng`
    else if (validSalary(job.salary_effective_million)) display = `${salary(job.salary_effective_million)} triệu/tháng`

    return (
        <article className="job-card">
            <div className="job-heading">
                <div>
                    <h3>{job.title || 'Tin tuyển dụng'}</h3>
                    <p>{[job.company, job.location_std].filter(Boolean).join(' · ')}</p>
                </div>
                <span className="pill">{Math.round(job.skill_coverage * 100)}% kỹ năng khớp</span>
            </div>
            <p className="job-salary">{display} <small>{estimated ? 'Ước tính' : 'Công bố'}</small></p>
            <p><strong>Khớp</strong> {job.matched_skills}</p>
            {job.missing_skills && <p><strong>Còn thiếu</strong> {job.missing_skills}</p>}
            <a className="job-link" href={job.url} target="_blank" rel="noopener noreferrer">Xem tin gốc ↗</a>
            <RoadmapPanel job={job} profileSkills={profileSkills} />
        </article>
    )
}

