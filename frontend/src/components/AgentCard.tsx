import { useEffect, useRef } from 'react'
import type { AgentName, AgentState } from '../types'

const AGENT_META: Record<AgentName, { icon: string; label: string; color: string }> = {
  VisionAgent: { icon: '👁', label: 'Vision', color: 'cyan' },
  LogisticsAgent: { icon: '🗺', label: 'Logistics', color: 'violet' },
  ResourceAgent: { icon: '🏥', label: 'Resources', color: 'emerald' },
}

const STATUS_BADGE: Record<AgentState['status'], { label: string; cls: string }> = {
  idle: { label: 'STANDBY', cls: 'bg-slate-700 text-slate-400' },
  running: { label: 'RUNNING', cls: 'bg-cyan-900/60 text-cyan-300 animate-pulse' },
  complete: { label: 'COMPLETE', cls: 'bg-green-900/60 text-green-300' },
  error: { label: 'ERROR', cls: 'bg-red-900/60 text-red-300' },
}

interface Props {
  name: AgentName
  agent: AgentState
}

export default function AgentCard({ name, agent }: Props) {
  const meta = AGENT_META[name]
  const badge = STATUS_BADGE[agent.status]
  const logsRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (logsRef.current) {
      logsRef.current.scrollTop = logsRef.current.scrollHeight
    }
  }, [agent.logs.length])

  const borderColor = {
    cyan: 'border-cyan-800',
    violet: 'border-violet-800',
    emerald: 'border-emerald-800',
  }[meta.color]

  const headerColor = {
    cyan: 'text-cyan-400',
    violet: 'text-violet-400',
    emerald: 'text-emerald-400',
  }[meta.color]

  return (
    <div className={`flex flex-col bg-slate-900 border ${borderColor} rounded-lg overflow-hidden`}>
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800">
        <div className="flex items-center gap-2">
          <span className="text-lg">{meta.icon}</span>
          <span className={`font-bold text-sm uppercase tracking-widest ${headerColor}`}>
            {meta.label}
          </span>
          {agent.phase > 0 && (
            <span className="text-xs text-slate-600 ml-1">Phase {agent.phase}</span>
          )}
        </div>
        <div className="flex items-center gap-3">
          {agent.elapsed !== null && (
            <span className="text-xs text-slate-500">{agent.elapsed.toFixed(1)}s</span>
          )}
          <span className={`text-xs font-mono px-2 py-0.5 rounded ${badge.cls}`}>
            {badge.label}
          </span>
        </div>
      </div>

      {/* Live log */}
      <div
        ref={logsRef}
        className="flex-1 overflow-y-auto px-4 py-3 min-h-[160px] max-h-[280px] space-y-0.5"
      >
        {agent.logs.length === 0 && agent.status === 'idle' && (
          <p className="text-slate-600 text-xs">Waiting for dispatch...</p>
        )}
        {agent.logs.map((entry) => (
          <div key={entry.id} className="log-line">
            <span className={entry.message.startsWith('→') ? 'tool' : ''}>{entry.message}</span>
            {entry.detail && <span className="detail">{entry.detail.slice(0, 80)}</span>}
          </div>
        ))}
        {agent.error && (
          <div className="text-red-400 text-xs mt-1">{agent.error}</div>
        )}
      </div>

      {/* Result summary */}
      {(agent.status === 'complete' && agent.result != null)
        ? <ResultSummary name={name} result={agent.result} />
        : null}
    </div>
  )
}

function ResultSummary({ name, result }: { name: AgentName; result: unknown }) {
  const r = result as Record<string, unknown>

  if (name === 'VisionAgent') {
    const victims = (r.victims as unknown[]) ?? []
    const p1 = victims.filter((v) => (v as { triage_priority: string }).triage_priority === 'P1').length
    return (
      <div className="px-4 py-3 border-t border-slate-800 bg-slate-950/40 text-xs text-slate-400 space-y-1">
        <div className="flex justify-between">
          <span>Victims detected</span>
          <span className="text-slate-200 font-medium">{r.total_victims_detected as number}</span>
        </div>
        <div className="flex justify-between">
          <span>Priority P1</span>
          <span className="text-red-400 font-medium">{p1}</span>
        </div>
        <div className="flex justify-between">
          <span>Critical zones</span>
          <span className="text-slate-200">{(r.critical_zones as string[]).join(', ')}</span>
        </div>
      </div>
    )
  }

  if (name === 'LogisticsAgent') {
    const routes = (r.routes as unknown[]) ?? []
    const blocked = (r.blocked_roads as string[]) ?? []
    return (
      <div className="px-4 py-3 border-t border-slate-800 bg-slate-950/40 text-xs text-slate-400 space-y-1">
        <div className="flex justify-between">
          <span>Routes planned</span>
          <span className="text-slate-200 font-medium">{routes.length}</span>
        </div>
        <div className="flex justify-between">
          <span>Blocked roads</span>
          <span className="text-amber-400 font-medium">{blocked.length}</span>
        </div>
        <div className="flex justify-between">
          <span>Staging areas</span>
          <span className="text-slate-200">{(r.recommended_staging_areas as string[]).length}</span>
        </div>
      </div>
    )
  }

  if (name === 'ResourceAgent') {
    const assignments = (r.assignments as unknown[]) ?? []
    const overloaded = (r.overloaded_hospitals as string[]) ?? []
    return (
      <div className="px-4 py-3 border-t border-slate-800 bg-slate-950/40 text-xs text-slate-400 space-y-1">
        <div className="flex justify-between">
          <span>Assignments</span>
          <span className="text-slate-200 font-medium">{assignments.length}</span>
        </div>
        <div className="flex justify-between">
          <span>Overloaded hospitals</span>
          <span className={overloaded.length > 0 ? 'text-red-400 font-medium' : 'text-slate-200'}>
            {overloaded.length}
          </span>
        </div>
        <div className="flex justify-between">
          <span>Extra resources needed</span>
          <span className="text-slate-200">
            {(r.additional_resources_needed as string[]).length}
          </span>
        </div>
      </div>
    )
  }

  return null
}
