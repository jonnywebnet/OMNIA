export type ProviderId =
  | 'gemini'
  | 'groq'
  | 'openrouter'
  | 'cohere'
  | 'cloudflare'
  | 'nvidia'
  | 'sambanova'

export type MessageRole = 'user' | 'assistant' | 'system'

export interface ProviderField {
  key: string
  label: string
  secret: boolean
  required: boolean
  placeholder: string
  help_text: string
  has_value: boolean
}

export interface ProviderStatus {
  id: ProviderId
  name: string
  short_name: string
  official_url: string
  docs_url: string
  description: string
  configured: boolean
  fields: ProviderField[]
  default_models: string[]
  supports_abort: boolean
}

export interface ChatMessage {
  id: string
  role: MessageRole
  content: string
  model?: string
  createdAt: number
}

export interface ProviderCatalogResponse {
  providers: ProviderStatus[]
  configured_count: number
}

export interface ModelsResponse {
  provider: ProviderId
  models: { id: string; label?: string; source: 'provider' | 'fallback' }[]
  dynamic: boolean
}
