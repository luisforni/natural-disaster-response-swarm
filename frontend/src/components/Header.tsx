import { useEffect, useState } from 'react'
import type { ProviderInfo, SwarmConfig } from '../types'

interface Props {
  config: SwarmConfig
  onChange: (c: SwarmConfig) => void
  status: string
}

export default function Header({ config, onChange, status }: Props) {
  const [providers, setProviders] = useState<ProviderInfo[]>([])

  useEffect(() => {
    fetch('/api/providers')
      .then((r) => r.json())
      .then((d) => setProviders(d.providers))
      .catch(() => {})
  }, [])

  const currentProvider = providers.find((p) => p.id === config.provider)
  const models = currentProvider?.models ?? []

  const handleProvider = (id: string) => {
    const p = providers.find((pr) => pr.id === id)
    onChange({ ...config, provider: id, model: p?.models[0] ?? '' })
  }

  const statusDot = {
    idle: 'bg-slate-600',
    running: 'bg-cyan-400 animate-pulse',
    complete: 'bg-green-400',
    error: 'bg-red-400',
  }[status] ?? 'bg-slate-600'

  return (
    <header className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-950/80 backdrop-blur sticky top-0 z-10">
      <div className="flex items-center gap-3">
        <span className="text-red-500 text-xl">🚨</span>
        <div>
          <h1 className="font-bold text-slate-100 text-sm uppercase tracking-widest">
            Disaster Response Swarm
          </h1>
          <p className="text-slate-600 text-xs">Multi-agent autonomous crisis coordination</p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {/* Status dot */}
        <div className="flex items-center gap-1.5">
          <div className={`w-2 h-2 rounded-full ${statusDot}`} />
          <span className="text-xs text-slate-500 uppercase">{status}</span>
        </div>

        {/* Provider selector */}
        <select
          value={config.provider}
          onChange={(e) => handleProvider(e.target.value)}
          disabled={status === 'running'}
          className="bg-slate-800 border border-slate-700 text-slate-300 text-xs rounded px-2 py-1.5 focus:outline-none focus:border-slate-500 disabled:opacity-50"
        >
          {providers.map((p) => (
            <option key={p.id} value={p.id} disabled={!p.available}>
              {p.name}{!p.available ? ' (no key)' : ''}
            </option>
          ))}
          {providers.length === 0 && <option value={config.provider}>{config.provider}</option>}
        </select>

        {/* Model selector */}
        <select
          value={config.model}
          onChange={(e) => onChange({ ...config, model: e.target.value })}
          disabled={status === 'running'}
          className="bg-slate-800 border border-slate-700 text-slate-300 text-xs rounded px-2 py-1.5 focus:outline-none focus:border-slate-500 disabled:opacity-50 max-w-[200px]"
        >
          {models.map((m) => (
            <option key={m} value={m}>{m}</option>
          ))}
          {models.length === 0 && <option value={config.model}>{config.model}</option>}
        </select>
      </div>
    </header>
  )
}
