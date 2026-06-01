import type { DisasterEvent, DisasterZone } from '../types'

const SEVERITY_CLS: Record<DisasterZone['severity'], string> = {
  critical: 'text-red-400 bg-red-900/30',
  high: 'text-amber-400 bg-amber-900/30',
  medium: 'text-yellow-400 bg-yellow-900/30',
  low: 'text-green-400 bg-green-900/30',
}

interface Props {
  event: DisasterEvent
}

export default function DisasterPanel({ event }: Props) {
  return (
    <div className="bg-slate-900 border border-red-900/60 rounded-lg overflow-hidden">
      <div className="flex items-center gap-3 px-4 py-3 bg-red-950/40 border-b border-red-900/40">
        <span className="text-red-400 text-lg">⚠</span>
        <div>
          <h2 className="text-red-300 font-bold text-sm uppercase tracking-widest">
            {event.disaster_type} — M{event.magnitude}
          </h2>
          <p className="text-slate-400 text-xs mt-0.5">{event.id}</p>
        </div>
        <div className="ml-auto text-right">
          <div className="text-2xl font-bold text-red-300">{event.total_estimated_trapped}</div>
          <div className="text-xs text-slate-500">est. trapped</div>
        </div>
      </div>

      <div className="px-4 py-3">
        <p className="text-slate-400 text-xs mb-3">{event.description}</p>
        <div className="grid gap-2">
          {event.affected_zones.map((zone) => (
            <ZoneRow key={zone.id} zone={zone} />
          ))}
        </div>
      </div>
    </div>
  )
}

function ZoneRow({ zone }: { zone: DisasterZone }) {
  const sev = SEVERITY_CLS[zone.severity]
  return (
    <div className="flex items-center gap-2 text-xs text-slate-400 py-1 border-b border-slate-800/60 last:border-0">
      <span className={`font-bold px-1.5 py-0.5 rounded text-xs ${sev}`}>{zone.id}</span>
      <span className="flex-1 truncate">{zone.name}</span>
      <span className={`font-medium ${sev.split(' ')[0]}`}>{zone.severity.toUpperCase()}</span>
      <span className="text-slate-500 w-16 text-right">{zone.structure_collapse_pct.toFixed(0)}% col.</span>
      <span className="text-red-400 w-12 text-right font-medium">{zone.estimated_trapped} pers.</span>
      {!zone.accessible_by_road && (
        <span className="text-amber-500 text-xs" title="No road access">✈</span>
      )}
    </div>
  )
}
