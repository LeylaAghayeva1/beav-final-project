// Live monitoring metrics (rubric C4): value, threshold, status and the reason for each threshold.
// The numbers come from GET /api/v1/admin/metrics (backend: app/monitoring/rules.py + metrics.py).
import { useQuery } from '@tanstack/react-query'
import { adminApi } from '../../api/admin'
import { Loader, SectionTitle } from '../../components/ui'

const STATUS = {
  ok: { label: 'OK', color: 'var(--good, #5E8C61)' },
  alert: { label: 'ALERT', color: 'var(--bad)' },
  waiting: { label: 'Waiting for data', color: 'var(--muted)' },
}

function formatValue(m) {
  if (m.value === null) return '–'
  return m.unit === '%' ? `${m.value}%` : `${m.value} ${m.unit}`
}

export default function MetricsPanel() {
  const query = useQuery({ queryKey: ['admin', 'metrics'], queryFn: adminApi.metrics, refetchInterval: 10_000 })
  return (
    <>
      <SectionTitle right={<span className="small muted">Updates every 10 s</span>}>Live metrics</SectionTitle>
      <Loader query={query}>
        {(d) => (
          <>
            <div className="card flat table-wrap">
              <table>
                <thead><tr><th>Metric</th><th>Type</th><th>Now</th><th>Alert when</th><th>Status</th></tr></thead>
                <tbody>{d.metrics.map((m) => (
                  <tr key={m.key}>
                    <td><b>{m.name}</b><br /><span className="small muted">{m.reason}</span></td>
                    <td className="small">{m.category}</td>
                    <td style={{ whiteSpace: 'nowrap' }}>{formatValue(m)}<br /><span className="small muted">{m.samples} samples · {m.window}</span></td>
                    <td className="small" style={{ whiteSpace: 'nowrap' }}>{m.threshold_label}</td>
                    <td><b style={{ color: STATUS[m.status].color, fontSize: '.8rem' }}>{STATUS[m.status].label}</b></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
            <p className="small muted" style={{ marginTop: 8 }}>
              Applications: {d.business.applications_last_24h} in the last 24 h, {d.business.applications_last_7_days} in 7 days ·
              AI calls in the last hour: {d.ai.calls_last_hour} ({d.ai.fallbacks_last_hour} answered by backup rules) ·
              Response steps for every alert: docs/RUNBOOK.md
            </p>
          </>
        )}
      </Loader>
    </>
  )
}
