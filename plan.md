# Plano do projeto Multi-Model AI Chatbox

## Objetivo e limites

Construir um minisite local para testar sete provedores de IA de forma independente: Google Gemini API, GroqCloud, OpenRouter, Cohere, Cloudflare Workers AI, NVIDIA NIM e SambaNova Cloud. Cada provedor terá seu próprio chat, configuração, credencial, modelo e estado de conversa em memória de sessão. O projeto não terá orquestração entre provedores, memória permanente, usuários, banco de dados, RAG ou deploy externo.

A aplicação será executada com `docker compose up --build`. O frontend será React + Vite + TypeScript. O backend será Python + FastAPI. O backend será o único componente que receberá credenciais e fará chamadas aos provedores. As credenciais serão persistidas em `data/.env`, montado como diretório local no container, e nunca serão devolvidas ao frontend, armazenadas no navegador ou registradas em logs.

## Arquitetura de implementação

- `frontend/`: SPA React/Vite/TypeScript. Mantém os históricos separados por provedor somente em memória, exibe o wizard inicial quando nenhuma configuração existe, permite configurar credenciais e modelo e chama a API REST do backend.
- `backend/app/`: FastAPI, schemas Pydantic, serviço seguro de configuração e uma classe/adaptador independente para cada provedor.
- `backend/app/providers/`: módulos específicos por provedor. Cada módulo define autenticação, endpoint, payload, parsing de resposta, listagem de modelos quando suportada e tradução de erros.
- `data/`: diretório persistente criado pelo Compose. O arquivo `data/.env` é escrito pelo backend e fica ignorado pelo Git.
- `docker-compose.yml`: frontend servido por Nginx e backend servido por Uvicorn, ambos limitados a portas publicadas em `127.0.0.1`.
- `README.md` e `.env.example`: execução, arquitetura, segurança, limitações de validação real e instruções de configuração pela interface.

O backend usará uma allowlist explícita de campos configuráveis por provedor. O endpoint de configuração aceitará somente os campos declarados no schema do provedor e fará escrita atômica no arquivo persistente. A configuração carregada em memória será atualizada imediatamente após a gravação. Os endpoints de status devolverão apenas `configured`, campos públicos e modelo selecionado; valores secretos serão sempre omitidos.

A API REST terá rotas para status/configuração, salvar configuração, testar conexão, listar modelos e enviar mensagens. O corpo de cada requisição de chat incluirá apenas o provedor selecionado, modelo, mensagens da conversa atual e parâmetros permitidos. O backend aplicará timeout, tratamento de status HTTP, normalização de mensagens de erro e limites de tamanho.

## Design

### Estilos considerados

- **Terminal editorial / observatório de modelos** — probabilidade 0,06.
- **Painel SaaS claro e modular** — probabilidade 0,04.
- **Cartões neon futuristas** — probabilidade 0,03.

Foi escolhido **Terminal editorial / observatório de modelos**.

### Design Movement

Uma estação de teste técnico inspirada em consoles de engenharia e interfaces editoriais de documentação: densa o suficiente para mostrar estado e detalhes, mas com hierarquia visual calma e legível.

### Core Principles

1. Cada provedor é uma estação independente, sem mistura de histórico ou configuração.
2. Estado operacional deve ser visível: configurado, pendente, testando, respondendo ou com erro.
3. Configuração e conversa ficam no mesmo contexto, sem exigir navegação técnica fora da interface.
4. A interface privilegia legibilidade, feedback imediato e responsividade real.

### Color Philosophy

A base usa carvão azulado e superfícies grafite para reduzir brilho durante testes longos. Verde mineral representa conexão validada; âmbar representa configuração pendente; vermelho queimado representa falha; azul elétrico é reservado para ações primárias. O contraste será alto sem depender apenas de cor: ícones, rótulos e estados textuais acompanham cada sinal.

### Layout Paradigm

Navegação lateral fixa no desktop e faixa horizontal rolável no mobile. O conteúdo principal usa uma coluna de conversa ampla, com um painel de configuração contextual no topo e uma barra de composição fixa na base. Não haverá dashboard genérico nem grade de cards como estrutura principal.

### Signature Elements

- Marcador vertical de estado ao lado de cada provedor.
- Rótulos monoespaçados para identificadores de modelo, endpoints e status.
- Linha de telemetria discreta no cabeçalho da conversa mostrando provedor, modelo e quantidade de mensagens da sessão.

### Interaction Philosophy

A interface deve explicar o próximo passo. Provedores pendentes mostram a ação de configurar; erros informam o tipo de falha e a correção provável; testes de conexão não exigem enviar uma mensagem. Trocar de aba preserva o estado da aba anterior apenas durante a sessão.

### Animation

Usar transições curtas de 150–220 ms para troca de aba, abertura de configuração e entrada de mensagens. O carregamento será um indicador discreto de atividade, sem animações contínuas excessivas. Erros aparecem com uma transição de entrada curta e permanecem até serem resolvidos ou descartados.

### Typography System

Usar `Inter` ou fonte de sistema para texto de leitura e `IBM Plex Mono` ou fallback monoespaçado para identificadores técnicos, estados e metadados. H1 compacto; títulos de seção em 12–13px com espaçamento de letras; corpo em 14–16px; mensagens com largura confortável e line-height generoso.

### Brand Essence

Um laboratório local para comparar chamadas reais de múltiplos provedores sem abstrair as diferenças importantes. Personalidade: técnico, direto e controlável.

### Brand Voice

- Headline: “Sete provedores. Sete estações de teste.”
- CTA: “Configurar provedor” e “Testar conexão”.

### Wordmark & Logo

Um monograma `07/` formado por sete barras verticais, com uma barra azul elétrica destacando a estação ativa. O símbolo será feito em CSS/SVG inline simples, sem imagem externa.

### Signature Brand Color

Azul elétrico `#55A7FF`, usado apenas em seleção ativa, links e ações principais para manter a cor reconhecível.

## Evidência das integrações

Os endpoints, formatos de payload, modelos e campos adicionais serão implementados somente após a consolidação da documentação oficial vigente de cada provedor. Quando a API não oferecer listagem dinâmica ou a documentação não confirmar um modelo gratuito estável, o produto mostrará uma lista padrão explicitamente documentada e permitirá substituição manual apenas onde isso for seguro.

## Execução e validação

A validação será feita no repositório local por inspeção de código, typecheck/build do frontend, import/compilação do backend, subida dos containers, chamadas HTTP locais e testes automatizados dos fluxos de configuração, persistência, isolamento por provedor e sanitização de segredos. Chamadas reais a cada provedor só serão declaradas validadas quando houver uma chave real disponível; sem ela, o README registrará essa limitação de forma explícita.
