# NexusOps — Projeto Integrador (Arquitetura Híbrida PHP + Python IA/RPA + React)

Sistema Web completo construído em arquitetura híbrida de serviços para gestão de **Itens/Estoque** e **Serviços**, integrado a um **Microsserviço de I.A. & RPA em Python (FastAPI)** que conversa diretamente com a **API REST em PHP 8.2+ (SQLite/PDO)** e conta com suíte de **Testes E2E em Selenium WebDriver**.

---

## Arquitetura do Sistema

```mermaid
flowchart TB
    User["Usuário / Browser"] --> FE["Front-End Web (React + Vite + Tailwind)\nPorta 5173"]
    FE -->|REST + JWT HS256| PHP["Back-End Core (PHP 8.2+ REST API)\nPorta 8000"]
    FE -->|POST /api/chat/message| PY["Microsserviço IA & RPA (Python FastAPI)\nPorta 8001"]
    PY -->|httpx + Bearer JWT| PHP
    PHP -->|PDO| DB[("SQLite\nbackend-php/database.sqlite")]
    PY -->|Auditoria RPA| RPT["chatbot-python/reports/\nrelatorio_auditoria.csv & .json"]
    SEL["Testes E2E (pytest + Selenium)"] -.-> FE
```

### Estrutura de Pastas
- `/backend-php` — API RESTful em PHP 8.2+ puro (JWT HMAC-SHA256, `password_hash` bcrypt, PDO SQLite com auto-migração e seed inicial).
- `/chatbot-python` — Microsserviço FastAPI modularizado em:
  1. `app/api/routes.py` (Intermediário de Mensagem)
  2. `app/core/dialog_manager.py` (Gerenciamento de Diálogo, histórico de 10 mensagens e fluxo de confirmação)
  3. `app/core/agent_orchestrator.py` (Orquestração LLM Gemini/OpenAI com Function Calling + Fallback Determinístico Local 100% offline)
  4. `app/services/php_api_client.py` (Integração assíncrona `httpx` com Back-End PHP e gravação em `/api/chat-logs`)
  5. `app/services/rpa_service.py` (Auditoria RPA de estoque crítico `< 5` e geração de CSV/JSON)
  6. `app/core/nlg_generator.py` (Gerador de Linguagem Natural em Markdown)
- `/frontend` — Interface Dark Tech responsiva em React + Vite + Tailwind CSS + Lucide Icons com widget flutuante de Chatbot e sincronização automática das telas.
- `/tests/selenium` — Testes automatizados ponta a ponta (`test_integrador.py`) e documentação técnica (`DOCUMENTACAO_TESTES_SELENIUM.md`).

---

## Credenciais Padrão (Seed Automático)

Na primeira requisição ao Back-End PHP, o arquivo `backend-php/database.sqlite` é criado automaticamente com tabelas, registros iniciais de exemplo e o usuário administrador:

- **E-mail:** `admin@sistema.com`
- **Senha:** `Admin@123`

---

## Como Executar o Sistema (3 Terminais Separados)

### Terminal 1 — Back-End Principal em PHP (Porta `8000`)
```bash
cd backend-php
php -S localhost:8000 -t public
```
> Verifique em: `http://localhost:8000/api/health`

### Terminal 2 — Microsserviço de I.A. & RPA em Python (Porta `8001`)
```bash
cd chatbot-python
python3 -m venv .venv
source .venv/bin/activate        # No Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 8001 --reload
```
> Verifique em: `http://localhost:8001/api/health`  
> *(Opcional)* Copie `.env.example` para `.env` e defina `LLM_API_KEY` (Gemini ou OpenAI). Sem chave, o **Motor PLN Local** funciona 100% offline.

### Terminal 3 — Front-End Web em React/Vite (Porta `5173`)
```bash
cd frontend
npm install
npm run dev
```
> Acesse no navegador: `http://localhost:5173`

---

## Como Executar os Testes Automatizados Selenium (`pytest`)

Com os **3 serviços rodando** nas portas `8000`, `8001` e `5173`, abra um 4º terminal:

```bash
cd tests/selenium
pip install -r requirements.txt

# Execução em modo headless (ideal para CI/Linux):
HEADLESS=true pytest -v test_integrador.py

# Execução abrindo o navegador Chrome visível:
HEADLESS=false pytest -v test_integrador.py
```

Consulte a documentação completa de testes e seletores `data-testid` em [`tests/selenium/DOCUMENTACAO_TESTES_SELENIUM.md`](tests/selenium/DOCUMENTACAO_TESTES_SELENIUM.md).

---

## Exemplos de Comandos para o Chatbot IA

- *"Listar itens"*
- *"Cadastre 15 unidades de Mouse Gamer por 120 reais na categoria Periféricos"*
- *"Buscar item Teclado"*
- *"Atualizar item Mouse Gamer quantidade 25 preço 110"*
- *"Excluir item Mouse Gamer"* *(aciona confirmação de segurança `sim`/`não`)*
- *"Crie o serviço Manutenção Preventiva por 80 reais a hora com duração de 2h"*
- *"Inativar serviço Manutenção Preventiva"*
- *"Executar auditoria de estoque e gerar relatório"* *(gera `relatorio_auditoria.csv` e `relatorio_auditoria.json`)*