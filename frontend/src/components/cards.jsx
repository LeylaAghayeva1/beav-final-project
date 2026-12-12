// Cards used on several pages (Discover, Groups, Activity), so pages don't import from each other.
import { Link } from 'react-router-dom'
import { Status, Tags, formatDate } from './ui'

export function FormCard({ f, reason }) {
  return (
    <Link to={`/forms/${f.id}`} className="card link">
      <div className="row between">
        <span className="small muted">{f.org_name}</span>
        {f.my_status ? <Status value={f.my_status} /> : null}
      </div>
      <h3 style={{ marginTop: 6 }}>{f.title}</h3>
      <div className="card-meta">
        {f.event_date && <span>📅 {formatDate(f.event_date)}</span>}
        {f.location && <span>📍 {f.location}</span>}
        {f.capacity && <span>{f.spots_left > 0 ? `${f.spots_left} spots left` : 'Full · waitlist'}</span>}
      </div>
      {reason && <p className="small" style={{ background: 'var(--blue)', borderRadius: 10, padding: '6px 10px' }}>✨ {reason}</p>}
      <Tags tags={f.tags} />
    </Link>
  )
}

export function GroupCard({ g, reason }) {
  return (
    <Link to={`/groups/${g.id}`} className="card link">
      <span className="small muted">{g.org_name} · group</span>
      <h3 style={{ marginTop: 6 }}>{g.name}</h3>
      <div className="card-meta"><span>👥 {g.members} member{g.members === 1 ? '' : 's'}</span>{g.joined && <span>· joined</span>}</div>
      {reason && <p className="small" style={{ background: 'var(--blue)', borderRadius: 10, padding: '6px 10px' }}>✨ {reason}</p>}
      {g.description && <p className="small muted">{g.description}</p>}
      <Tags tags={g.tags} />
    </Link>
  )
}
