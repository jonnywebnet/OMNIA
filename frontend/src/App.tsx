import { useEffect, useMemo, useRef, useState } from 'react'
import {
  ApiError,
  loadModels,
  loadProviders,
  saveProviderConfig,
  sendChat,
  testProvider,
} from './api'
import type { ChatMessage, ModelsResponse, ProviderId, ProviderStatus } from './types'

const providerOrder: ProviderId[] = ['gemini', 'groq', 'openrouter', 'cohere', 'cloudflare', 'nvidia', 'sambanova']

const icons: Record<ProviderId, string> = {
  gemini: 'G',
  groq: 'GQ',
  openrouter: 'OR',
  cohere: 'CO',
  cloudflare: 'CF',
  nvidia: 'NV',
  sambanova: 'SN',
}

function makeId() {
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

function initialMessages(): Record<ProviderId, ChatMessage[]> {
  return Object.fromEntries(providerOrder.map((id) => [id, []])) as unknown as Record<ProviderId, ChatMessage[]>
}

function friendlyError(error: unknown) {
  if (error instanceof ApiError) return error.message
  return 'Não foi possível concluir a operação. Tente novamente.'
}

function App() {
  const [providers, setProviders] = useState<ProviderStatus[]>([])
  const [configuredCount, setConfiguredCount] = useState(0)
  const [activeId, setActiveId] = useState<ProviderId>('gemini')
  const [messages, setMessages] = useState(initialMessages)
  const [draft, setDraft] = useState('')
  const [models, setModels] = useState<Record<ProviderId, ModelsResponse | null>>({} as Record<ProviderId, ModelsResponse | null>)
  const [selectedModels, setSelectedModels] = useState<Partial<Record<ProviderId, string>>>({})
  const [loadingCatalog, setLoadingCatalog] = useState(true)
  const [modelLoading, setModelLoading] = useState(false)
  const [busy, setBusy] = useState(false)
  const [testing, setTesting] = useState(false)
  const [configOpen, setConfigOpen] = useState(false)
  const [configValues, setConfigValues] = useState<Record<string, string>>({})
  const [notice, setNotice] = useState<{ kind: 'error' | 'success' | 'info'; text: string } | null>(null)
  const abortRef = useRef<AbortController | null>(null)
  const modelAbortRef = useRef<AbortController | null>(null)

  const active = useMemo(() => providers.find((provider) => provider.id === activeId), [providers, activeId])
  const activeMessages = messages[activeId] ?? []
  const activeModels = models[activeId]
  const selectedModel = selectedModels[activeId] ?? activeModels?.models[0]?.id ?? active?.default_models[0] ?? ''

  async function refreshCatalog() {
    try {
      const result = await loadProviders()
      const ordered = providerOrder.map((id) => result.providers.find((provider) => provider.id === id)).filter(Boolean) as ProviderStatus[]
      setProviders(ordered)
      setConfiguredCount(result.configured_count)
    } catch (error) {
      setNotice({ kind: 'error', text: friendlyError(error) })
    } finally {
      setLoadingCatalog(false)
    }
  }

  useEffect(() => {
    void refreshCatalog()
  }, [])

  useEffect(() => {
    if (!active?.configured) {
      setModelLoading(false)
      return
    }
    modelAbortRef.current?.abort()
    const controller = new AbortController()
    modelAbortRef.current = controller
    setModelLoading(true)
    void loadModels(active.id, controller.signal)
      .then((result) => {
        setModels((current) => ({ ...current, [active.id]: result }))
        setSelectedModels((current) => ({
          ...current,
          [active.id]: current[active.id] ?? result.models[0]?.id ?? active.default_models[0],
        }))
      })
      .catch((error: unknown) => {
        if ((error as DOMException)?.name !== 'AbortError') {
          setNotice({ kind: 'info', text: `Não foi possível listar modelos agora. O modelo padrão continua disponível.` })
        }
      })
      .finally(() => setModelLoading(false))
    return () => controller.abort()
  }, [active?.id, active?.configured])

  useEffect(() => {
    setConfigValues({})
    setNotice(null)
  }, [activeId])

  function selectProvider(id: ProviderId) {
    if (busy) return
    setActiveId(id)
    setConfigOpen(false)
  }

  function updateConfig(key: string, value: string) {
    setConfigValues((current) => ({ ...current, [key]: value }))
  }

  async function handleSaveConfig(event: React.FormEvent) {
    event.preventDefault()
    if (!active) return
    setNotice(null)
    try {
      const result = await saveProviderConfig(active.id, configValues)
      setNotice({ kind: 'success', text: result.message })
      setConfigOpen(false)
      await refreshCatalog()
    } catch (error) {
      setNotice({ kind: 'error', text: friendlyError(error) })
    }
  }

  async function handleTest() {
    if (!active?.configured || testing) return
    setTesting(true)
    setNotice(null)
    try {
      const result = await testProvider(active.id)
      setNotice({ kind: 'success', text: `Conexão confirmada usando ${result.model}.` })
    } catch (error) {
      setNotice({ kind: 'error', text: friendlyError(error) })
    } finally {
      setTesting(false)
    }
  }

  function stopGeneration() {
    abortRef.current?.abort()
    abortRef.current = null
    setBusy(false)
  }

  async function handleSend(event?: React.FormEvent) {
    event?.preventDefault()
    const content = draft.trim()
    if (!content || busy || !active) return
    if (!active.configured) {
      setConfigOpen(true)
      setNotice({ kind: 'info', text: 'Configure este provedor antes de enviar uma mensagem.' })
      return
    }

    const userMessage: ChatMessage = { id: makeId(), role: 'user', content, createdAt: Date.now() }
    const nextMessages = [...activeMessages, userMessage]
    setMessages((current) => ({ ...current, [activeId]: nextMessages }))
    setDraft('')
    setBusy(true)
    setNotice(null)
    const controller = new AbortController()
    abortRef.current = controller
    try {
      const result = await sendChat(activeId, selectedModel, nextMessages.map(({ role, content: text }) => ({ role, content: text })), controller.signal)
      setMessages((current) => ({
        ...current,
        [activeId]: [...(current[activeId] ?? []), { id: makeId(), role: 'assistant', content: result.content, model: result.model, createdAt: Date.now() }],
      }))
    } catch (error) {
      if ((error as DOMException)?.name !== 'AbortError') {
        setNotice({ kind: 'error', text: friendlyError(error) })
      }
    } finally {
      abortRef.current = null
      setBusy(false)
    }
  }

  function clearConversation() {
    if (busy) return
    setMessages((current) => ({ ...current, [activeId]: [] }))
    setNotice({ kind: 'info', text: 'Conversa atual limpa. O histórico permanece somente nesta sessão.' })
  }

  if (loadingCatalog) {
    return <div className="app-shell centered-state"><div className="loader-ring" /><p>Carregando estações de teste…</p></div>
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true"><span>0</span><span>7</span><i /></div>
          <div>
            <div className="eyebrow">LOCAL LAB / 01</div>
            <h1>Model stations</h1>
          </div>
        </div>
        <p className="brand-copy">Sete provedores. Sete estações de teste independentes.</p>
        <div className="side-label">PROVEDORES <span>{configuredCount}/7 prontos</span></div>
        <nav className="provider-list" aria-label="Provedores">
          {providers.map((provider) => (
            <button
              className={`provider-tab ${activeId === provider.id ? 'is-active' : ''}`}
              key={provider.id}
              onClick={() => selectProvider(provider.id)}
              type="button"
            >
              <span className="provider-icon">{icons[provider.id]}</span>
              <span className="provider-tab-copy"><strong>{provider.short_name}</strong><small>{provider.configured ? 'pronto para conversar' : 'configuração pendente'}</small></span>
              <span className={`status-dot ${provider.configured ? 'is-ready' : ''}`} />
            </button>
          ))}
        </nav>
        <div className="sidebar-foot">
          <span className="local-lock">●</span>
          <span>Execução local<br /><small>Credenciais ficam no backend</small></span>
        </div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <div className="station-heading">
            <div className="eyebrow">ESTAÇÃO / {active ? active.short_name.toUpperCase() : '—'}</div>
            <h2>{active?.name ?? 'Provedor'}</h2>
          </div>
          <div className="top-actions">
            {active?.configured && <button className="quiet-button" onClick={() => void handleTest()} disabled={testing} type="button">{testing ? 'Testando…' : 'Testar conexão'}</button>}
            <button className="outline-button" onClick={() => setConfigOpen((open) => !open)} type="button">{active?.configured ? 'Configuração' : 'Configurar provedor'}</button>
          </div>
        </header>

        {configuredCount === 0 && (
          <section className="setup-banner">
            <div className="setup-number">01</div>
            <div><strong>Comece por uma estação.</strong><p>Cadastre a credencial de qualquer provedor abaixo. Você poderá adicionar os demais depois, sem editar arquivos ou reiniciar o Docker.</p></div>
            <button className="text-button" onClick={() => setConfigOpen(true)} type="button">Abrir configuração →</button>
          </section>
        )}

        {notice && <div className={`notice notice-${notice.kind}`} role="status"><span>{notice.kind === 'error' ? '!' : notice.kind === 'success' ? '✓' : 'i'}</span>{notice.text}<button onClick={() => setNotice(null)} aria-label="Fechar aviso" type="button">×</button></div>}

        {configOpen && active && (
          <section className="config-panel">
            <div className="section-heading"><div><div className="eyebrow">CONFIGURAÇÃO SEGURA</div><h3>{active.name}</h3></div><a href={active.docs_url} target="_blank" rel="noreferrer">Documentação oficial ↗</a></div>
            <p className="config-intro">A credencial é enviada somente ao backend local e gravada em armazenamento protegido. Nunca é devolvida ao navegador. Deixe um campo em branco para manter uma credencial já cadastrada.</p>
            <form onSubmit={handleSaveConfig}>
              <div className="config-fields">
                {active.fields.map((field) => (
                  <label className="field" key={field.key}>
                    <span>{field.label}{field.required && <b>*</b>}</span>
                    <input
                      type={field.secret ? 'password' : 'text'}
                      value={configValues[field.key] ?? ''}
                      placeholder={field.has_value ? 'Cadastrado — digite para substituir' : field.placeholder}
                      autoComplete="off"
                      onChange={(event) => updateConfig(field.key, event.target.value)}
                    />
                    {field.help_text && <small>{field.help_text}</small>}
                  </label>
                ))}
              </div>
              <div className="config-footer"><span className="security-note">● Nenhuma chave é salva no navegador</span><div><a className="secondary-link" href={active.official_url} target="_blank" rel="noreferrer">Obter credencial ↗</a><button className="primary-button" type="submit">Salvar configuração</button></div></div>
            </form>
          </section>
        )}

        <section className="conversation-panel">
          <div className="conversation-meta">
            <div><span className={`live-indicator ${active?.configured ? '' : 'pending'}`} /> {active?.configured ? 'conexão disponível' : 'aguardando configuração'}</div>
            <div className="telemetry"><span>{activeMessages.length} mensagens</span><span className="meta-separator">/</span><span className="mono">{selectedModel || 'modelo pendente'}</span></div>
          </div>
          <div className="message-stream" aria-live="polite">
            {activeMessages.length === 0 ? (
              <div className="empty-state"><div className="empty-glyph">{active ? icons[active.id] : '07'}</div><div className="eyebrow">CANAL LIMPO</div><h3>Converse com {active?.short_name ?? 'este provedor'}</h3><p>{active?.configured ? 'Envie uma mensagem para iniciar uma nova conversa nesta estação.' : 'Configure uma credencial para habilitar o envio de mensagens.'}</p></div>
            ) : activeMessages.map((message) => (
              <article className={`message-row ${message.role}`} key={message.id}><div className="message-label">{message.role === 'user' ? 'VOCÊ' : active?.short_name.toUpperCase()}</div><div className="message-bubble">{message.content}<div className="message-time">{message.model ? `modelo ${message.model}` : 'agora'}</div></div></article>
            ))}
            {busy && <div className="message-row assistant"><div className="message-label">{active?.short_name.toUpperCase()}</div><div className="message-bubble typing"><span /><span /><span /></div></div>}
          </div>
          <div className="composer-wrap">
            <form className="composer" onSubmit={handleSend}>
              <textarea value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); void handleSend() } }} placeholder={active?.configured ? 'Escreva uma mensagem…' : 'Configure o provedor para começar…'} disabled={!active?.configured || busy} rows={1} />
              <div className="composer-actions"><select aria-label="Modelo" value={selectedModel} onChange={(event) => setSelectedModels((current) => ({ ...current, [activeId]: event.target.value }))} disabled={!active?.configured || modelLoading || !activeModels?.models.length}>{activeModels?.models.map((model) => <option value={model.id} key={model.id}>{model.id}</option>)}{!activeModels?.models.length && <option value={selectedModel}>{modelLoading ? 'Carregando modelos…' : selectedModel || 'Modelo padrão'}</option>}</select><button className="clear-button" type="button" onClick={clearConversation} disabled={!activeMessages.length || busy}>Limpar</button>{busy ? <button className="stop-button" type="button" onClick={stopGeneration}>Parar</button> : <button className="send-button" type="submit" disabled={!draft.trim() || !active?.configured}>Enviar <span>↗</span></button>}</div>
            </form>
            <p className="composer-hint">Enter envia · Shift + Enter quebra linha · histórico somente nesta sessão</p>
          </div>
        </section>
      </main>
    </div>
  )
}

export default App
