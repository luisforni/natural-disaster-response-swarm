import { useState } from 'react'
import AgentCard from './components/AgentCard'
import DisasterPanel from './components/DisasterPanel'
import Header from './components/Header'
import { useSwarm } from './hooks/useSwarm'
import type { AgentName, SwarmConfig } from './types'

const AGENT_NAMES: AgentName[] = ['VisionAgent', 'LogisticsAgent', 'ResourceAgent']

const SCENARIOS = [
  { id: 'bogota', label: 'Bogotá', sub: 'M6.8 · 5 zonas · ~127 atrapados' },
  { id: 'medellin', label: 'Medellín', sub: 'M6.2 · 3 zonas · ~52 atrapados' },
]

export default function App() {
  const { state, start, reset } = useSwarm()
  const [config, setConfig] = useState<SwarmConfig>({
    scenario: 'bogota',
    provider: 'ollama',
    model: 'llama3.1',
  })

  const isRunning = state.status === 'running'
  const isComplete = state.status === 'complete'

  const handleDeploy = () => {
    if (isRunning) return
    start(config)
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Header config={config} onChange={setConfig} status={state.status} />

      <main className="flex-1 px-6 py-6 space-y-6 max-w-7xl mx-auto w-full">
        {/* Scenario selector + Deploy button */}
        <div className="flex items-center gap-3 flex-wrap">
          {SCENARIOS.map((s) => (
            <button
              key={s.id}
              onClick={() => !isRunning && setConfig({ ...config, scenario: s.id })}
              disabled={isRunning}
              className={`flex flex-col px-4 py-2.5 rounded-lg border text-left transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                config.scenario === s.id
                  ? 'border-red-600 bg-red-950/40 text-red-300'
                  : 'border-slate-700 bg-slate-900 text-slate-400 hover:border-slate-500'
              }`}
            >
              <span className="font-bold text-sm">{s.label}</span>
              <span className="text-xs opacity-70">{s.sub}</span>
            </button>
          ))}

          <div className="ml-auto flex gap-2">
            {isComplete && (
              <button
                onClick={reset}
                className="px-4 py-2.5 rounded-lg border border-slate-700 text-slate-400 text-sm hover:border-slate-500 transition-colors"
              >
                Reset
              </button>
            )}
            <button
              onClick={handleDeploy}
              disabled={isRunning}
              className="px-6 py-2.5 rounded-lg bg-red-700 hover:bg-red-600 disabled:bg-red-900 disabled:cursor-not-allowed text-white font-bold text-sm uppercase tracking-widest transition-colors flex items-center gap-2"
            >
              {isRunning ? (
                <>
                  <span className="inline-block w-2 h-2 bg-white rounded-full animate-pulse" />
                  Deploying...
                </>
              ) : (
                '▶ Deploy Swarm'
              )}
            </button>
          </div>
        </div>

        {/* Disaster event panel */}
        {state.event && <DisasterPanel event={state.event} />}

        {/* Phase indicator */}
        {isRunning && (
          <div className="text-xs text-slate-600 flex items-center gap-2">
            <span className="text-cyan-500 animate-pulse">●</span>
            Phase 1: VisionAgent + LogisticsAgent running concurrently →
            Phase 2: ResourceAgent (uses vision output)
          </div>
        )}

        {/* Agent cards grid */}
        {(state.status !== 'idle' || state.event) && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {AGENT_NAMES.map((name) => (
              <AgentCard key={name} name={name} agent={state.agents[name]} />
            ))}
          </div>
        )}

        {/* Summary bar */}
        {isComplete && state.summary && (
          <div className="bg-green-950/40 border border-green-800/60 rounded-lg px-6 py-4 flex flex-wrap gap-6 items-center">
            <span className="text-green-400 font-bold text-sm uppercase tracking-widest">
              ✓ Swarm complete — {state.elapsed?.toFixed(1)}s
            </span>
            <div className="flex gap-6 text-sm ml-auto flex-wrap">
              <Stat label="Victims located" value={state.summary.victims_found} color="text-red-400" />
              <Stat label="Routes planned" value={state.summary.routes_planned} color="text-violet-400" />
              <Stat label="Assignments" value={state.summary.assignments_made} color="text-emerald-400" />
            </div>
          </div>
        )}

        {/* Error state */}
        {state.status === 'error' && state.error && (
          <div className="bg-red-950/40 border border-red-800/60 rounded-lg px-6 py-4 text-red-400 text-sm">
            Error: {state.error}
          </div>
        )}

        {/* Empty state */}
        {state.status === 'idle' && !state.event && (
          <div className="flex flex-col items-center justify-center py-24 text-slate-700 space-y-3">
            <div className="text-6xl">🚨</div>
            <p className="text-lg font-bold uppercase tracking-widest">Swarm on standby</p>
            <p className="text-sm">Select a scenario, configure a provider, and deploy</p>
          </div>
        )}
      </main>
    </div>
  )
}

function Stat({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="text-center">
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
      <div className="text-xs text-slate-500">{label}</div>
    </div>
  )
}
