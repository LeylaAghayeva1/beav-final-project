// Discover community groups / see the ones I joined (FR-08)
import { useState } from 'react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { groupsApi } from '../../api/groups'
import { GroupCard } from '../../components/cards'
import { Empty, Loader } from '../../components/ui'

export default function Groups() {
  const [tab, setTab] = useState('all')
  const [q, setQ] = useState('')
  const query = useQuery({
    queryKey: ['groups', tab, q],
    queryFn: () => groupsApi.discover({ q, joinedOnly: tab === 'mine' }),
    placeholderData: keepPreviousData,
  })
  return (
    <>
      <div className="page-head">
        <div><h1>Community groups</h1><p className="muted">Meet people who care about the same things.</p></div>
        <div className="segmented">
          <button className={tab === 'all' ? 'on' : ''} onClick={() => setTab('all')}>Discover</button>
          <button className={tab === 'mine' ? 'on' : ''} onClick={() => setTab('mine')}>Joined</button>
        </div>
      </div>
      <input className="search" placeholder="Search groups…" value={q} onChange={(e) => setQ(e.target.value)} style={{ marginBottom: 16 }} />
      <Loader query={query}>
        {(rows) => rows.length === 0
          ? <Empty title={tab === 'mine' ? "You haven't joined a group yet" : 'No groups found'} />
          : <div className="grid">{rows.map((g) => <GroupCard key={g.id} g={g} />)}</div>}
      </Loader>
    </>
  )
}
