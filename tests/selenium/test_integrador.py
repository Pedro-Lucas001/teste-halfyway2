from __future__ import annotations

import time
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

from conftest import ADMIN_EMAIL, ADMIN_PASSWORD, FRONTEND_URL, login_as_admin


def _find_row_by_text(driver, table_testid: str, text: str):
    rows = driver.find_elements(By.CSS_SELECTOR, f'[data-testid="{table_testid}"] tbody tr')
    for row in rows:
        if text in row.text:
            return row
    return None


def test_01_login_invalido_e_valido(driver, wait):
    """
    Teste 1: Valida rejeição de credenciais inválidas com alerta visual
    e autenticação bem-sucedida com admin@sistema.com / Admin@123.
    """
    driver.get(f"{FRONTEND_URL}/login")

    email_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="input-email"]')))
    password_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-password"]')
    toggle_btn = driver.find_element(By.CSS_SELECTOR, '[data-testid="toggle-password"]')
    login_btn = driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-login"]')

    # Tentativa com credenciais inválidas
    email_input.send_keys("naoexiste@sistema.com")
    password_input.send_keys("SenhaIncorreta999")
    login_btn.click()

    error_box = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="login-error"]')))
    assert "inválid" in error_box.text.lower() or "credenciais" in error_box.text.lower()

    # Valida alternância de visualização de senha
    assert password_input.get_attribute("type") == "password"
    toggle_btn.click()
    assert password_input.get_attribute("type") == "text"
    toggle_btn.click()
    assert password_input.get_attribute("type") == "password"

    # Login válido com usuário padrão
    email_input.clear()
    email_input.send_keys(ADMIN_EMAIL)
    password_input.clear()
    password_input.send_keys(ADMIN_PASSWORD)
    login_btn.click()

    wait.until(EC.url_contains("/dashboard"))
    metric_card = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="metric-total-itens"]')))
    assert metric_card.is_displayed()


def test_02_crud_itens_completo(driver, wait):
    """
    Teste 2: CRUD completo de Itens via interface web:
    Criar -> Verificar na tabela -> Editar -> Verificar edição -> Excluir -> Verificar remoção.
    """
    login_as_admin(driver, wait)

    nav_itens = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="nav-itens"]')))
    nav_itens.click()
    wait.until(EC.url_contains("/itens"))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="table-itens"]')))

    suffix = str(int(time.time()))[-5:]
    nome_criado = f"Teclado Selenium {suffix}"
    nome_editado = f"Teclado Selenium Editado {suffix}"

    # 1. Criar item
    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-novo-item"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-item"]')))

    driver.find_element(By.CSS_SELECTOR, '[data-testid="input-item-nome"]').send_keys(nome_criado)
    driver.find_element(By.CSS_SELECTOR, '[data-testid="input-item-descricao"]').send_keys("Item criado por teste E2E.")
    cat_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-item-categoria"]')
    cat_input.clear()
    cat_input.send_keys("Periféricos")
    qtd_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-item-quantidade"]')
    qtd_input.clear()
    qtd_input.send_keys("10")
    preco_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-item-preco"]')
    preco_input.clear()
    preco_input.send_keys("350.50")

    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-salvar-item"]').click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-item"]')))

    # 2. Verificar na tabela
    wait.until(lambda d: _find_row_by_text(d, "table-itens", nome_criado) is not None)
    row = _find_row_by_text(driver, "table-itens", nome_criado)
    assert row is not None
    item_id = row.get_attribute("data-testid").replace("item-row-", "")

    # 3. Editar item
    driver.find_element(By.CSS_SELECTOR, f'[data-testid="btn-edit-item-{item_id}"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-item"]')))

    nome_field = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-item-nome"]')
    nome_field.clear()
    nome_field.send_keys(nome_editado)
    qtd_field = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-item-quantidade"]')
    qtd_field.clear()
    qtd_field.send_keys("25")
    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-salvar-item"]').click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-item"]')))

    wait.until(lambda d: _find_row_by_text(d, "table-itens", nome_editado) is not None)
    edited_row = _find_row_by_text(driver, "table-itens", nome_editado)
    assert "25" in edited_row.text

    # 4. Excluir item
    driver.find_element(By.CSS_SELECTOR, f'[data-testid="btn-delete-item-{item_id}"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-confirm-delete"]')))
    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-confirm-delete"]').click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-confirm-delete"]')))

    wait.until(lambda d: _find_row_by_text(d, "table-itens", nome_editado) is None)


def test_03_crud_servicos_completo(driver, wait):
    """
    Teste 3: CRUD completo de Serviços via interface web:
    Criar -> Editar status para INATIVO -> Excluir -> Verificar remoção.
    """
    login_as_admin(driver, wait)

    nav_servicos = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="nav-servicos"]')))
    nav_servicos.click()
    wait.until(EC.url_contains("/servicos"))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="table-servicos"]')))

    suffix = str(int(time.time()))[-5:]
    titulo_servico = f"Suporte Remoto Selenium {suffix}"

    # 1. Criar serviço ATIVO
    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-novo-servico"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-servico"]')))

    driver.find_element(By.CSS_SELECTOR, '[data-testid="input-servico-titulo"]').send_keys(titulo_servico)
    driver.find_element(By.CSS_SELECTOR, '[data-testid="input-servico-descricao"]').send_keys(
        "Serviço validado via Selenium WebDriver."
    )
    valor_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-servico-valor-hora"]')
    valor_input.clear()
    valor_input.send_keys("145.00")
    duracao_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="input-servico-duracao"]')
    duracao_input.clear()
    duracao_input.send_keys("3h")
    Select(driver.find_element(By.CSS_SELECTOR, '[data-testid="select-servico-status"]')).select_by_value("ATIVO")

    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-salvar-servico"]').click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-servico"]')))

    wait.until(lambda d: _find_row_by_text(d, "table-servicos", titulo_servico) is not None)
    row = _find_row_by_text(driver, "table-servicos", titulo_servico)
    servico_id = row.get_attribute("data-testid").replace("servico-row-", "")
    assert "ATIVO" in row.text

    # 2. Editar status para INATIVO via modal de edição
    driver.find_element(By.CSS_SELECTOR, f'[data-testid="btn-edit-servico-{servico_id}"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-servico"]')))
    Select(driver.find_element(By.CSS_SELECTOR, '[data-testid="select-servico-status"]')).select_by_value("INATIVO")
    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-salvar-servico"]').click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-servico"]')))

    wait.until(
        lambda d: "INATIVO"
        in d.find_element(By.CSS_SELECTOR, f'[data-testid="servico-status-{servico_id}"]').text
    )

    # 3. Excluir serviço
    driver.find_element(By.CSS_SELECTOR, f'[data-testid="btn-delete-servico-{servico_id}"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-confirm-delete"]')))
    driver.find_element(By.CSS_SELECTOR, '[data-testid="btn-confirm-delete"]').click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="modal-confirm-delete"]')))

    wait.until(lambda d: _find_row_by_text(d, "table-servicos", titulo_servico) is None)


def test_04_chatbot_python_integra_php_e_sqlite(driver, wait):
    """
    Teste 4: Fluxo integrado Front-End -> Chatbot Python (8001) -> API PHP (8000) -> SQLite.
    Abre o chat, envia comando natural para cadastrar item, valida resposta da IA,
    verifica atualização automática na tabela de Itens e persistência após reload,
    e testa o fluxo de confirmação de exclusão no Gerenciador de Diálogo.
    """
    login_as_admin(driver, wait)

    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="nav-itens"]'))).click()
    wait.until(EC.url_contains("/itens"))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="table-itens"]')))

    suffix = str(int(time.time()))[-5:]
    nome_item_ia = f"Headset IA {suffix}"

    # Abrir widget do Chatbot
    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-toggle"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="chat-panel"]')))

    initial_bot_msgs = len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]'))

    # Enviar comando em linguagem natural
    chat_input = driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-input"]')
    chat_input.send_keys(f"Cadastre 15 unidades de {nome_item_ia} por 199 reais na categoria Periféricos")
    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-send"]').click()

    # Aguardar resposta da IA
    wait.until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')) > initial_bot_msgs
    )
    bot_messages = driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')
    last_reply = bot_messages[-1].text
    assert "cadastrado com sucesso" in last_reply.lower()
    assert nome_item_ia in last_reply

    # Validar atualização automática da tabela de Itens (sem reload)
    wait.until(lambda d: _find_row_by_text(d, "table-itens", nome_item_ia) is not None)
    created_row = _find_row_by_text(driver, "table-itens", nome_item_ia)
    assert "15" in created_row.text
    assert "Periféricos" in created_row.text

    # Recarregar página para comprovar persistência real no SQLite via PHP
    driver.refresh()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="table-itens"]')))
    wait.until(lambda d: _find_row_by_text(d, "table-itens", nome_item_ia) is not None)

    # Limpeza validando o fluxo de confirmação do DialogManager via Chatbot
    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-toggle"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="chat-panel"]')))
    count_before_del = len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]'))

    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-input"]').send_keys(f"Excluir item {nome_item_ia}")
    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-send"]').click()
    wait.until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')) > count_before_del
    )
    confirm_prompt = driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')[-1].text
    assert "confirmação necessária" in confirm_prompt.lower() or "tem certeza" in confirm_prompt.lower()

    count_before_yes = len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]'))
    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-input"]').send_keys("sim")
    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-send"]').click()
    wait.until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')) > count_before_yes
    )
    deleted_reply = driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')[-1].text
    assert "excluído com sucesso" in deleted_reply.lower()

    wait.until(lambda d: _find_row_by_text(d, "table-itens", nome_item_ia) is None)


def test_05_chatbot_rpa_auditoria_estoque(driver, wait):
    """
    Teste 5 (Complementar): Aciona o chip de Relatório RPA de Estoque no Chatbot,
    valida o retorno analítico e confirma a geração de relatorio_auditoria.csv e .json.
    """
    login_as_admin(driver, wait)

    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-toggle"]').click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-testid="chat-panel"]')))

    initial_bot_msgs = len(driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]'))
    driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-chip-rpa-estoque"]').click()

    wait.until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')) > initial_bot_msgs
    )
    last_reply = driver.find_elements(By.CSS_SELECTOR, '[data-testid="chat-message-bot"]')[-1].text
    assert "auditoria rpa concluído" in last_reply.lower()
    assert "relatorio_auditoria.csv" in last_reply

    repo_root = Path(__file__).resolve().parents[2]
    csv_report = repo_root / "chatbot-python" / "reports" / "relatorio_auditoria.csv"
    json_report = repo_root / "chatbot-python" / "reports" / "relatorio_auditoria.json"
    assert csv_report.exists() and csv_report.stat().st_size > 0
    assert json_report.exists() and json_report.stat().st_size > 0
