# Documentação Técnica — Suíte de Testes Automatizados E2E (Selenium WebDriver)

## 1. Arquitetura do Ambiente de Testes

A suíte de testes ponta a ponta (E2E) valida a integração completa da arquitetura híbrida do Projeto Integrador: **Front-End React (5173)**, **Back-End REST PHP + SQLite (8000)** e **Microsserviço de I.A. & RPA Python FastAPI (8001)**.

```mermaid
flowchart LR
    PT["pytest + Selenium WebDriver (Chrome)"] --> FE["Front-End React/Vite\nhttp://localhost:5173"]
    FE -->|REST + JWT Bearer| PHP["Back-End Core PHP 8.2+\nhttp://localhost:8000"]
    FE -->|POST /api/chat/message| PY["Microsserviço IA/RPA FastAPI\nhttp://localhost:8001"]
    PY -->|httpx + JWT Forwarding| PHP
    PHP --> DB[("SQLite\ndatabase.sqlite")]
    PY --> RPA["Relatórios RPA\nrelatorio_auditoria.csv / .json"]
```

### Estratégia Técnica Adotada
- **Seletores Estáveis (`data-testid` e `id`):** Todos os elementos interativos possuem atributos únicos e independentes de estilização CSS.
- **Esperas Explícitas (`WebDriverWait` + `ExpectedConditions`):** Elimina falhas intermitentes (*flaky tests*) causadas por latência de rede entre React, FastAPI e PHP.
- **Isolamento de Massa de Dados:** Registros criados nos testes recebem sufixo dinâmico baseado em timestamp e são removidos ao final de cada cenário.
- **Modo Headless Configurável:** Suporta execução visual (para apresentações) ou *headless* (para pipelines CI/CD) via variável `HEADLESS`.

---

## 2. Pré-Requisitos

| Componente | Versão Mínima | Observação |
| :--- | :--- | :--- |
| **PHP** | 8.2+ | Extensões `pdo_sqlite`, `sqlite3`, `mbstring`, `json` habilitadas |
| **Python** | 3.10+ | Para o microsserviço FastAPI e para a suíte `pytest`/`selenium` |
| **Node.js / npm** | 18+ | Para o Front-End React + Vite |
| **Google Chrome** | Recente | Driver gerenciado automaticamente pelo `webdriver-manager` (ou `chromedriver` no `PATH`) |

### Serviços que Devem Estar Ativos Antes da Execução
1. **Back-End PHP:** `http://localhost:8000/api/health`
2. **Microsserviço Chatbot Python:** `http://localhost:8001/api/health`
3. **Front-End React (Vite):** `http://localhost:5173`

---

## 3. Passos de Execução

### 3.1 Instalar Dependências de Teste
```bash
cd tests/selenium
pip install -r requirements.txt
```

### 3.2 Executar Todos os Testes (Modo Headless)
```bash
HEADLESS=true pytest -v test_integrador.py
```

### 3.3 Executar com Navegador Visível (Apresentação / Debug)
```bash
HEADLESS=false pytest -v test_integrador.py
```

### 3.4 Executar um Caso de Teste Específico
```bash
pytest -v test_integrador.py -k "test_04_chatbot_python_integra_php_e_sqlite"
```

---

## 4. Matriz de Casos de Teste

| ID | Cenário | Pré-condições | Passos de Execução | Resultado Esperado |
| :--- | :--- | :--- | :--- | :--- |
| **CT-01** | Login com credenciais inválidas e login válido (`test_01_login_invalido_e_valido`) | Serviços 5173 e 8000 ativos; seed padrão criado | 1. Acessar `/login`.<br>2. Informar e-mail/senha inválidos e clicar em Entrar.<br>3. Validar alerta de erro.<br>4. Testar botão exibir/ocultar senha.<br>5. Preencher `admin@sistema.com` / `Admin@123` e clicar em Entrar. | Alerta `[data-testid="login-error"]` exibido na tentativa inválida; redirecionamento para `/dashboard` com cards de métricas visíveis após login válido. |
| **CT-02** | CRUD completo de Itens via UI (`test_02_crud_itens_completo`) | Usuário autenticado | 1. Navegar para `/itens`.<br>2. Clicar em **Novo Item**, preencher formulário e salvar.<br>3. Conferir exibição na tabela.<br>4. Abrir edição do item, alterar nome e quantidade e salvar.<br>5. Clicar em excluir e confirmar no modal. | Item criado aparece imediatamente na tabela, atualizações persistem visualmente e o registro é removido após confirmação. |
| **CT-03** | CRUD completo de Serviços via UI (`test_03_crud_servicos_completo`) | Usuário autenticado | 1. Navegar para `/servicos`.<br>2. Criar novo serviço com status `ATIVO`.<br>3. Abrir edição, alterar status para `INATIVO` e salvar.<br>4. Excluir serviço pelo modal de confirmação. | Serviço criado como `ATIVO`, badge atualizado para `INATIVO` após edição e linha removida da tabela após exclusão. |
| **CT-04** | Integração Chatbot Python → PHP → SQLite (`test_04_chatbot_python_integra_php_e_sqlite`) | Serviços 5173, 8000 e 8001 ativos; usuário autenticado | 1. Acessar `/itens` e abrir o widget do Chatbot.<br>2. Enviar comando natural: *"Cadastre 15 unidades de Headset IA ... por 199 reais na categoria Periféricos"*.<br>3. Validar resposta Markdown da IA.<br>4. Confirmar inclusão automática na tabela.<br>5. Recarregar a página (`F5`) e validar persistência.<br>6. Enviar *"Excluir item ..."* e confirmar com *"sim"*. | Chatbot executa `POST /api/itens` no PHP, tabela atualiza sem reload, item permanece após refresh (persistido em SQLite), e exclusão exige e respeita confirmação do `DialogManager`. |
| **CT-05** | Automação RPA — Auditoria de Estoque (`test_05_chatbot_rpa_auditoria_estoque`) | Serviços 5173, 8000 e 8001 ativos; usuário autenticado | 1. Abrir o widget do Chatbot.<br>2. Clicar no chip rápido **"Relatório RPA de estoque"**.<br>3. Validar retorno analítico na conversa.<br>4. Verificar existência física de `relatorio_auditoria.csv` e `.json`. | Resposta contém resumo do inventário, alertas críticos e confirmação dos arquivos gerados em `chatbot-python/reports/`. |

---

## 5. Tabela de Seletores `data-testid`

| Tela / Componente | Elemento | Seletor (`data-testid` / `id`) | Finalidade |
| :--- | :--- | :--- | :--- |
| **Login (`/login`)** | Campo E-mail | `input-email` | Entrada do e-mail do usuário |
| **Login (`/login`)** | Campo Senha | `input-password` | Entrada da senha |
| **Login (`/login`)** | Botão Olho (Senha) | `toggle-password` | Alterna visibilidade da senha |
| **Login (`/login`)** | Botão Entrar | `btn-login` | Submete autenticação para PHP |
| **Login (`/login`)** | Alerta de Erro | `login-error` | Exibe erro retornado pelo PHP (`401`) |
| **Layout / Sidebar** | Recolher Sidebar | `sidebar-toggle` | Expande/recolhe menu lateral |
| **Layout / Sidebar** | Link Dashboard | `nav-dashboard` | Navega para `/dashboard` |
| **Layout / Sidebar** | Link Itens | `nav-itens` | Navega para `/itens` |
| **Layout / Sidebar** | Link Serviços | `nav-servicos` | Navega para `/servicos` |
| **Layout / Sidebar** | Botão Sair | `btn-logout` | Limpa JWT e redireciona para `/login` |
| **Dashboard (`/dashboard`)** | Card Total Itens | `metric-total-itens` | Exibe contagem de itens e unidades |
| **Dashboard (`/dashboard`)** | Card Valor Estoque | `metric-valor-estoque` | Exibe valor total do inventário |
| **Dashboard (`/dashboard`)** | Card Estoque Crítico | `metric-estoque-critico` | Exibe quantidade de itens com `< 5` un. |
| **Dashboard (`/dashboard`)** | Card Serviços Ativos | `metric-servicos-ativos` | Exibe proporção de serviços ativos |
| **Dashboard (`/dashboard`)** | Tabela de Chat Logs | `dashboard-chat-logs` | Lista interações registradas no SQLite |
| **Itens (`/itens`)** | Busca Tempo Real | `search-itens` | Filtra itens na tabela |
| **Itens (`/itens`)** | Filtro Categoria | `filter-categoria` | Filtra itens por categoria |
| **Itens (`/itens`)** | Botão Novo Item | `btn-novo-item` | Abre modal de cadastro |
| **Itens (`/itens`)** | Tabela de Itens | `table-itens` | Container da listagem |
| **Itens (`/itens`)** | Linha do Item | `item-row-{id}` | Identifica linha específica por ID |
| **Itens (`/itens`)** | Editar / Excluir Item | `btn-edit-item-{id}` / `btn-delete-item-{id}` | Ações por registro |
| **Modal Item** | Container & Campos | `modal-item`, `input-item-nome`, `input-item-descricao`, `input-item-categoria`, `input-item-quantidade`, `input-item-preco`, `btn-salvar-item` | Formulário de criação/edição de item |
| **Serviços (`/servicos`)** | Busca / Filtro Status | `search-servicos`, `filter-status` | Filtragem em tempo real |
| **Serviços (`/servicos`)** | Botão Novo Serviço | `btn-novo-servico` | Abre modal de cadastro |
| **Serviços (`/servicos`)** | Tabela & Linha | `table-servicos`, `servico-row-{id}`, `servico-status-{id}` | Listagem e badge de status |
| **Serviços (`/servicos`)** | Ações por Linha | `btn-toggle-status-{id}`, `btn-edit-servico-{id}`, `btn-delete-servico-{id}` | Alternar status, editar e excluir |
| **Modal Serviço** | Container & Campos | `modal-servico`, `input-servico-titulo`, `input-servico-descricao`, `input-servico-valor-hora`, `input-servico-duracao`, `select-servico-status`, `btn-salvar-servico` | Formulário de criação/edição de serviço |
| **Modal Exclusão** | Confirmação | `modal-confirm-delete`, `btn-confirm-delete`, `btn-cancel-delete` | Confirmação de remoção destrutiva |
| **Chatbot Widget** | Botão Flutuante | `chat-toggle` | Abre/fecha painel do assistente |
| **Chatbot Widget** | Painel & Mensagens | `chat-panel`, `chat-messages`, `chat-message-user`, `chat-message-bot`, `chat-loading` | Conversa e estado de carregamento |
| **Chatbot Widget** | Chips Rápidos | `chat-chip-listar-itens`, `chat-chip-novo-servico`, `chat-chip-rpa-estoque` | Ações de 1 clique |
| **Chatbot Widget** | Campo & Envio | `chat-input`, `chat-send`, `chat-clear`, `chat-close` | Entrada de texto e controles do chat |
