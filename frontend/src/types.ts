export type AgentName = 'VisionAgent' | 'LogisticsAgent' | 'ResourceAgent'
export type AgentStatus = 'idle' | 'running' | 'complete' | 'error'
export type SwarmStatus = 'idle' | 'running' | 'complete' | 'error'

export interface LogEntry {
  id: number
  message: string
  detail?: string
  ts: number
}

export interface AgentState {
  status: AgentStatus
  phase: number
  logs: LogEntry[]
  result: unknown | null
  elapsed: number | null
  error: string | null
}

export interface DisasterZone {
  id: string
  name: string
  center: { lat: number; lon: number }
  severity: 'critical' | 'high' | 'medium' | 'low'
  structure_collapse_pct: number
  estimated_trapped: number
  hazards: string[]
  accessible_by_road: boolean
}

export interface DisasterEvent {
  id: string
  disaster_type: string
  magnitude: number
  epicenter: { lat: number; lon: number }
  timestamp: string
  affected_zones: DisasterZone[]
  description: string
  total_estimated_trapped: number
}

export interface SwarmState {
  status: SwarmStatus
  event: DisasterEvent | null
  agents: Record<AgentName, AgentState>
  elapsed: number | null
  summary: {
    victims_found: number
    routes_planned: number
    assignments_made: number
  } | null
  error: string | null
}

export interface ProviderInfo {
  id: string
  name: string
  models: string[]
  requires_key: boolean
  env_var: string | null
  available: boolean
}

export type WsMessage =
  | { type: 'connected'; scenario: string; provider: string; model: string }
  | { type: 'event_loaded'; data: DisasterEvent }
  | { type: 'agent_start'; agent: AgentName; phase: number }
  | { type: 'agent_progress'; agent: AgentName; message: string; detail?: string }
  | { type: 'agent_complete'; agent: AgentName; result?: unknown; elapsed: number }
  | { type: 'agent_error'; agent: AgentName; error: string }
  | { type: 'swarm_complete'; elapsed: number; summary: SwarmState['summary'] }
  | { type: 'error'; message: string }

export interface SwarmConfig {
  scenario: string
  provider: string
  model: string
}
