# Multi-Model AI Chatbox

Minisite local para testar sete provedores de IA em chats independentes. Cada estação mantém seu próprio histórico de sessão, modelo e configuração. O projeto não é um orquestrador de agentes e não possui memória permanente, usuários, banco de dados ou deploy externo.

## Execução

Requisitos: Docker com Docker Compose habilitado. Não é necessário instalar Node.js, Python ou dependências no computador do usuário.

```bash
docker compose up --build
```

Abra [http://localhost:5173](http://localhost:5173). Na primeira execução, escolha qualquer estação, abra **Configurar provedor**, use o link oficial para obter a credencial e salve pelo formulário. Não é necessário configurar os sete provedores para usar o primeiro.

Para encerrar:

```bash
docker compose down
```

O diretório `data/` é montado no backend. Depois do primeiro cadastro, o arquivo local `data/.env` contém as credenciais com permissão restrita dentro do container. Esse diretório está no `.gitignore` e não deve ser adicionado ao Git.

## Provedores e documentação oficial

A aplicação possui adaptadores independentes para Google Gemini API, GroqCloud, OpenRouter, Cohere, Cloudflare Workers AI, NVIDIA NIM e SambaNova Cloud. Os links exibidos na configuração apontam para os sites oficiais. As referências usadas para os contratos atuais são:

- [Gemini API — autenticação](https://ai.google.dev/gemini-api/docs/api-key), [GenerateContent](https://ai.google.dev/api/rest/v1beta/models/generateContent) e [listagem de modelos](https://ai.google.dev/api/rest/v1beta/models/list).
- [Groq — quickstart](https://console.groq.com/docs/quickstart), [compatibilidade OpenAI](https://console.groq.com/docs/openai), [modelos](https://console.groq.com/docs/models) e [erros](https://console.groq.com/docs/errors).
- [OpenRouter — autenticação](https://openrouter.ai/docs/api_reference/authentication), [Chat Completions](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion), [modelos](https://openrouter.ai/docs/api_reference/models) e [erros](https://openrouter.ai/docs/api_reference/errors-and-debugging).
- [Cohere — Chat](https://docs.cohere.com/reference/chat), [streaming](https://docs.cohere.com/reference/chat-stream), [modelos](https://docs.cohere.com/reference/list-models.md) e [erros](https://docs.cohere.com/reference/errors).
- [Cloudflare Workers AI — REST](https://developers.cloudflare.com/workers-ai/get-started/rest-api/), [compatibilidade OpenAI](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/), [modelos](https://developers.cloudflare.com/api/resources/ai/subresources/models/methods/list/) e [limites](https://developers.cloudflare.com/workers-ai/platform/limits/).
- [NVIDIA NIM — catálogo](https://build.nvidia.com/models) e [referência de inferência](https://docs.api.nvidia.com/nim/reference/openai-gpt-oss-20b-infer).
- [SambaNova — API keys e URLs](https://docs.sambanova.ai/docs/en/get-started/api-keys-urls), [modelos](https://docs.sambanova.ai/docs/en/models/sambacloud-models), [Chat Completions](https://docs.sambanova.ai/docs/api-reference/chat-completions/create-chat-based-completion.md) e [erros](https://docs.sambanova.ai/docs/en/api-reference/using-the-api/api-error-codes.md).

Os modelos são consultados dinamicamente quando o provedor oferece endpoint oficial. Quando a documentação não confirma uma listagem pública, como na API NVIDIA hospedada, a interface usa defaults documentados e permite alterar o código de modelo apenas por atualização do projeto.

## Segurança local

As credenciais são enviadas pelo formulário ao backend, nunca são devolvidas em respostas HTTP e não são armazenadas em `localStorage`, `sessionStorage` ou IndexedDB. O frontend recebe somente estado booleano, metadados públicos e mensagens de confirmação. A allowlist do backend impede gravar variáveis arbitrárias no arquivo. O Nginx publica apenas o frontend em `127.0.0.1:5173`; o backend não publica sua porta diretamente no host.

O build do frontend não recebe API keys. O `Dockerfile` não copia `data/`, `.env` ou qualquer segredo para a imagem. O backend usa timeouts, tradução de status de autenticação, limites, timeout, conexão e indisponibilidade em mensagens compreensíveis. A interrupção disponível na interface aborta a requisição HTTP; nem todos os provedores documentam cancelamento server-side.

## Estrutura

```text
backend/app/
  main.py                 API FastAPI e rotas REST
  config_store.py         persistência segura em data/.env
  provider_catalog.py     metadados e allowlist por provedor
  schemas.py              contratos Pydantic
  providers/              sete adaptadores independentes
frontend/src/
  App.tsx                 interface e estado por estação
  api.ts                  cliente REST sem credenciais
  styles.css              tema responsivo
  types.ts                tipos do frontend
data/                     estado local ignorado pelo Git
docker-compose.yml        execução local
```

## Validação

O build e o typecheck do frontend são executados com sucesso. A compilação sintática do backend também foi verificada. Os testes locais exercitam o armazenamento e a API sem depender de uma chave real. A comunicação real de cada provedor precisa ser validada na máquina do usuário depois que ele cadastrar uma credencial válida; uma falha de uma estação não aciona troca automática para outra.

Se um modelo deixar de existir ou mudar de permissão, use **Testar conexão** e atualize a seleção de modelos da própria estação. Catálogos, quotas, limites gratuitos e modelos podem mudar pelos provedores e não são tratados como garantias permanentes.
