import { Link } from 'react-router-dom'
import './RoadmapPanel.css'
export default function RoadmapPanel({job,profileSkills}) {
 return <div className="roadmap-panel"><Link className="roadmap-action" to="/roadmap/analyze" state={{job,profileSkills}}>Phân tích mức độ phù hợp →</Link></div>
}
