import { useCallback, useReducer, useRef } from 'react'
import type {
  AgentName,
  AgentState,
  LogEntry,
  SwarmConfig,
  SwarmState,
  WsMessage,
} from '../types'

type Action =
  | { type: 'START' }
  | { type: 'EVENT_LOADED'; event: SwarmState['event'] }
  | { type: 'AGENT_START'; agent: AgentName; phase: number }
  | { type: 'AGENT_LOG'; agent: AgentName; entry: LogEntry }
  | { type: 'AGENT_COMPLETE'; agent: AgentName; result: unknown; elapsed: number }
  | { type: 'AGENT_ERROR'; agent: AgentName; error: string }
  | { type: 'SWARM_COMPLETE'; elapsed: number; summary: SwarmState['summary'] }
  | { type: 'ERROR'; message: string }
  | { type: 'RESET' }

let _logSeq = 0

const emptyAgent = (): AgentState => ({
  status: 'idle',
  phase: 0,
  logs: [],
  result: null,
  elapsed: null,
  error: null,
})

const initialState: SwarmState = {
  status: 'idle',
  event: null,
  agents: {
    VisionAgent: emptyAgent(),
    LogisticsAgent: emptyAgent(),
    ResourceAgent: emptyAgent(),
  },
  elapsed: null,
  summary: null,
  error: null,
}

function patchAgent(
  agents: SwarmState['agents'],
  name: AgentName,
  patch: Partial<AgentState>,
): SwarmState['agents'] {
  return { ...agents, [name]: { ...agents[name], ...patch } }
}

function reducer(state: SwarmState, action: Action): SwarmState {
  switch (action.type) {
    case 'START':
      return { ...initialState, status: 'running' }

    case 'EVENT_LOADED':
      return { ...state, event: action.event }

    case 'AGENT_START':
      return {
        ...state,
        agents: patchAgent(state.agents, action.agent, { status: 'running', phase: action.phase }),
      }

    case 'AGENT_LOG': {
      const prev = state.agents[action.agent]
      return {
        ...state,
        agents: patchAgent(state.agents, action.agent, {
          logs: [...prev.logs.slice(-199), action.entry],
        }),
      }
    }

    case 'AGENT_COMPLETE':
      return {
        ...state,
        agents: patchAgent(state.agents, action.agent, {
          status: 'complete',
          result: action.result,
          elapsed: action.elapsed,
        }),
      }

    case 'AGENT_ERROR':
      return {
        ...state,
        agents: patchAgent(state.agents, action.agent, {
          status: 'error',
          error: action.error,
        }),
      }

    case 'SWARM_COMPLETE':
      return { ...state, status: 'complete', elapsed: action.elapsed, summary: action.summary }

    case 'ERROR':
      return { ...state, status: 'error', error: action.message }

    case 'RESET':
      return initialState

    default:
      return state
  }
}

function wsUrl(path: string): string {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const host = window.location.host
  return `${proto}//${host}${path}`
}

export function useSwarm() {
  const [state, dispatch] = useReducer(reducer, initialState)
  const wsRef = useRef<WebSocket | null>(null)

  const start = useCallback((config: SwarmConfig) => {
    wsRef.current?.close()
    dispatch({ type: 'START' })

    const ws = new WebSocket(wsUrl('/ws/swarm'))
    wsRef.current = ws

    ws.onopen = () => {
      ws.send(JSON.stringify(config))
    }

    ws.onmessage = (ev) => {
      const msg: WsMessage = JSON.parse(ev.data)

      switch (msg.type) {
        case 'event_loaded':
          dispatch({ type: 'EVENT_LOADED', event: msg.data })
          break

        case 'agent_start':
          dispatch({ type: 'AGENT_START', agent: msg.agent, phase: msg.phase })
          break

        case 'agent_progress':
          dispatch({
            type: 'AGENT_LOG',
            agent: msg.agent,
            entry: { id: ++_logSeq, message: msg.message, detail: msg.detail, ts: Date.now() },
          })
          break

        case 'agent_complete':
          dispatch({ type: 'AGENT_COMPLETE', agent: msg.agent, result: msg.result, elapsed: msg.elapsed })
          break

        case 'agent_error':
          dispatch({ type: 'AGENT_ERROR', agent: msg.agent, error: msg.error })
          break

        case 'swarm_complete':
          dispatch({ type: 'SWARM_COMPLETE', elapsed: msg.elapsed, summary: msg.summary })
          break

        case 'error':
          dispatch({ type: 'ERROR', message: msg.message })
          break
      }
    }

    ws.onerror = () => dispatch({ type: 'ERROR', message: 'WebSocket connection failed' })
    ws.onclose = () => {}
  }, [])

  const reset = useCallback(() => {
    wsRef.current?.close()
    dispatch({ type: 'RESET' })
  }, [])

  return { state, start, reset }
}
