import type { ChatMessage, ModelsResponse, ProviderCatalogResponse, ProviderId } from './types'

interface ApiErrorPayload {
  code?: string
  message?: string
  detail?: { code?: string; message?: string } | string
}

export class ApiError extends Error {
  code: string
  retryable: boolean

  constructor(message: string, code = 'request_error', retryable = false) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.retryable = retryable
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  })

  if (!response.ok) {
    let payload: ApiErrorPayload = {}
    try {
      payload = await response.json()
    } catch {
      // Mantém uma mensagem genérica quando o servidor não envia JSON.
    }
    const detail = typeof payload.detail === 'object' ? payload.detail : undefined
    const message = payload.message ?? detail?.message ?? (typeof payload.detail === 'string' ? payload.detail : undefined) ?? `Falha HTTP ${response.status}`
    throw new ApiError(message, payload.code ?? detail?.code ?? 'request_error', response.status >= 500 || response.status === 429)
  }
  return response.json() as Promise<T>
}

export function loadProviders(): Promise<ProviderCatalogResponse> {
  return request<ProviderCatalogResponse>('/api/providers')
}

export function saveProviderConfig(provider: ProviderId, values: Record<string, string>) {
  return request<{ provider: ProviderId; configured: boolean; message: string }>(`/api/providers/${provider}/config`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
}

export function testProvider(provider: ProviderId, signal?: AbortSignal) {
  return request<{ provider: ProviderId; ok: boolean; model: string }>(`/api/providers/${provider}/test`, {
    method: 'POST',
    signal,
    body: JSON.stringify({}),
  })
}

export function loadModels(provider: ProviderId, signal?: AbortSignal): Promise<ModelsResponse> {
  return request<ModelsResponse>(`/api/providers/${provider}/models`, { signal })
}

export function sendChat(
  provider: ProviderId,
  model: string,
  messages: Pick<ChatMessage, 'role' | 'content'>[],
  signal?: AbortSignal,
) {
  return request<{ provider: ProviderId; model: string; content: string; request_id?: string }>(`/api/providers/${provider}/chat`, {
    method: 'POST',
    signal,
    body: JSON.stringify({ model, messages, temperature: 0.7 }),
  })
}
