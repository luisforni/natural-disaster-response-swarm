import { useEffect, useState } from 'react'
import type { ProviderInfo, SwarmConfig } from '../types'

interface Props {
  config: SwarmConfig
  onChange: (c: SwarmConfig) => void
  status: string
}

export default function Header({ config, onChange, status }: Props) {
  const [providers, setProviders] = useState<ProviderInfo[]>([])

  const reload = () => {
    fetch('/api/providers')
      .then((r) => r.json())
      .then((d: { providers: ProviderInfo[] }) => {
        setProviders(d.providers)
        const current = d.providers.find((p) => p.id === config.provider)
        if (current && current.models.length > 0 && !current.models.includes(config.model)) {
          onChange({ ...config, model: current.models[0] })
        }
      })
      .catch(() => {})
  }

  useEffect(() => { reload() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const currentProvider = providers.find((p) => p.id === config.provider)
  const models = currentProvider?.models ?? []
  const ollamaUnavailable = config.provider === 'ollama' && currentProvider && !currentProvider.available
  const noModels = config.provider === 'ollama' && currentProvider?.available && models.length === 0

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
    <header className="flex flex-col border-b border-slate-800 bg-slate-950/80 backdrop-blur sticky top-0 z-10">
      <div className="flex items-center justify-between px-6 py-4">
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
            disabled={status === 'running' || models.length === 0}
            className="bg-slate-800 border border-slate-700 text-slate-300 text-xs rounded px-2 py-1.5 focus:outline-none focus:border-slate-500 disabled:opacity-50 max-w-[220px]"
          >
            {models.map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
            {models.length === 0 && (
              <option value="">{ollamaUnavailable ? 'Ollama offline' : 'Sin modelos'}</option>
            )}
          </select>

          {/* Refresh button */}
          <button
            onClick={reload}
            disabled={status === 'running'}
            title="Recargar modelos disponibles"
            className="text-slate-500 hover:text-slate-300 disabled:opacity-30 transition-colors text-sm"
          >
            ↺
          </button>
        </div>
      </div>

      {/* Ollama warning banner */}
      {ollamaUnavailable && (
        <div className="px-6 py-2 bg-amber-950/60 border-t border-amber-800/40 text-amber-400 text-xs flex items-center gap-2">
          <span>⚠</span>
          <span>Ollama no está disponible. Arranca Ollama en tu máquina y pulsa ↺</span>
        </div>
      )}
      {noModels && (
        <div className="px-6 py-2 bg-amber-950/60 border-t border-amber-800/40 text-amber-400 text-xs flex items-center gap-2">
          <span>⚠</span>
          <span>
            Ollama está activo pero sin modelos instalados.
            Ejecuta: <code className="bg-slate-800 px-1 rounded">ollama pull llama3.2</code>
            {' '}y pulsa ↺
          </span>
        </div>
      )}
    </header>
  )
}
