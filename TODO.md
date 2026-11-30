# TODO — Multi-Model AI Chatbox

## 1. Estrutura local e execução Docker

- [ ] Entregar frontend React + Vite + TypeScript e backend Python + FastAPI.
- [ ] Entregar `Dockerfile` do frontend quando necessário, `Dockerfile` do backend, `docker-compose.yml`, `.env.example`, `.gitignore` e README.
- [ ] Fazer `docker compose up --build` iniciar a aplicação sem instalação manual de dependências Python ou Node.
- [ ] Tornar o site acessível em localhost e restringir as portas publicadas ao ambiente local.
- [ ] Fazer o armazenamento persistente sobreviver à parada e reinicialização dos containers.

## 2. Interface e isolamento das sete estações

- [ ] Disponibilizar sete abas independentes para Google Gemini API, GroqCloud, OpenRouter, Cohere, Cloudflare Workers AI, NVIDIA NIM e SambaNova Cloud.
- [ ] Exibir área de mensagens, campo de texto, envio, indicador de carregamento, interrupção quando suportada, erros compreensíveis, identificação do modelo e botão de limpar conversa.
- [ ] Manter o histórico somente durante a sessão, separado por provedor; trocar de aba não pode misturar mensagens ou configurações.
- [ ] Permitir configurar um único provedor e usar o chat sem obrigar o cadastro dos sete.
- [ ] Mostrar provedores não configurados como pendentes e permitir cadastrá-los posteriormente.
- [ ] Exibir visualmente o estado da estação, provedor e modelo em uso, com layout responsivo.

## 3. Configuração inicial e credenciais

- [ ] Na primeira execução sem nenhuma credencial, apresentar tela de configuração inicial explicando que o cadastro é opcional por provedor.
- [ ] Para cada provedor, mostrar nome, link oficial, formulário seguro, salvar, status pendente/concluído, testar conexão e substituir credencial.
- [ ] Solicitar campos adicionais exigidos pelo provedor, incluindo Account ID do Cloudflare quando aplicável e demais parâmetros confirmados pela documentação oficial.
- [ ] Enviar credenciais do formulário ao backend; nunca armazená-las no frontend, localStorage, sessionStorage ou IndexedDB.
- [ ] Gravar credenciais somente em arquivo local persistente controlado pelo backend, atualizar a configuração em memória imediatamente e retornar apenas confirmação sem segredos.
- [ ] Usar allowlist de variáveis permitidas, escrita segura/atômica e `.gitignore` para impedir alterações arbitrárias e envio de credenciais ao GitHub.
- [ ] Nunca exibir chave completa após cadastro, registrar credenciais em logs ou enviar chaves a qualquer serviço que não seja o respectivo provedor.

## 4. Integrações oficiais independentes

- [ ] Implementar adaptador independente para cada um dos sete provedores, respeitando autenticação, endpoint, payload, resposta, modelos e parâmetros oficiais próprios.
- [ ] Priorizar modelos gratuitos documentados quando disponíveis e permitir seleção de outros modelos válidos do provedor.
- [ ] Consultar modelos via API quando houver endpoint oficial; usar modelo padrão documentado quando a listagem dinâmica não existir.
- [ ] Não inventar IDs de modelos, endpoints ou parâmetros; registrar no README as fontes oficiais e limitações de validação.
- [ ] Manter configurações, modelos, mensagens e erros de um provedor isolados dos demais.

## 5. API REST e tratamento de falhas

- [ ] Implementar endpoints REST para status, salvar configuração, testar conexão, listar modelos e enviar mensagens.
- [ ] Tratar chave inválida, credencial ausente, HTTP 429, limite de tokens, modelo indisponível, conexão, timeout, falhas de autenticação, indisponibilidade temporária e erros específicos dos provedores.
- [ ] Converter falhas técnicas em mensagens compreensíveis sem expor stack trace ou credenciais.
- [ ] Não trocar automaticamente de provedor quando uma aba falhar.
- [ ] Permitir interrupção de geração quando o transporte/provedor suportar cancelamento e documentar quando não suportar.

## 6. Testes e entrega no GitHub

- [ ] Verificar inicialização dos containers e comunicação frontend/backend.
- [ ] Verificar cadastro pela interface, persistência no arquivo local, ausência de exposição no frontend e persistência após reinicialização do Docker.
- [ ] Verificar funcionamento sem configurar todos os provedores, isolamento dos sete chats, envio/recebimento e tratamento de erros.
- [ ] Executar build/typecheck do frontend, verificação de import/compilação do backend e testes automatizados disponíveis.
- [ ] Validar com chave real cada integração quando uma credencial estiver disponível; sem credencial, documentar claramente que a comunicação real ainda precisa de validação.
- [ ] Fazer commit e push para `jonnywebnet/OMNIA` sem deploy externo e sem incluir chaves, arquivos privados ou dados de teste sensíveis.
