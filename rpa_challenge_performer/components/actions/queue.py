from typing import Any, Dict
import os
from utils.config import log_info, log_error

# Importações para Selenium (assume-se que estas funções estão em selenium_utils.py)
# Se não estiverem, devem ser criadas!
from components.services.selenium_utils import find_element, TypeText, Click 
from selenium.webdriver.common.by import By


class BusinessRuleException(Exception):
    """Exceção para falhas de dados que não devem ser re-tentadas (move para DLQ)."""
    pass

# Campos do RPA Challenge (devem corresponder aos cabeçalhos do Excel/JSON)
FIELD_HEADERS = [
    "First Name", "Last Name", "Company Name", 
    "Role in Company", "Address", "Email", "Phone Number"
]

# --- (Remover ou comentar todo o código antigo relacionado a CSV, _queue_items, initialize_queue, fetch_next_item) ---
# --- Manter apenas funções como _metrics_path e process_item ---


def process_item(item: Dict[str, Any], driver: Any, config: Dict[str, Any]) -> None:
    """
    Processa um item da fila (dados do Service Bus) preenchendo o RPA Challenge.
    
    Nota: A função deve garantir que todas as interações com o Service Bus 
    (complete/abandon) sejam tratadas no hook (process_item_error_handler).
    """
    if not isinstance(item, dict):
        raise BusinessRuleException("Item de transação inválido (não é um dicionário).")

    # 1. Navega para a URL (se necessário)
    challenge_url = config.get("url")
    if driver.current_url != challenge_url:
        log_info(f"Navegando para o RPA Challenge em: {challenge_url}")
        driver.get(challenge_url)

    # 2. Inicia o desafio se o botão 'Start' estiver visível
    try:
        start_button = find_element(driver, By.XPATH, "//button[text()='Start']", timeout=2)
        Click(driver, start_button, description="Botão Start")
        log_info("Desafio iniciado (clique em Start).")
    except Exception:
        # Ignora se o botão não for encontrado, pois já pode estar na tabela de preenchimento.
        pass 

    log_info(f"Iniciando preenchimento para: {item.get('First Name')} {item.get('Last Name')}")
    
    # 3. Preenchimento Dinâmico
    for header in FIELD_HEADERS:
        data_value = item.get(header, "")
        
        # Estratégia: Localiza o campo de input usando a LABEL associada, que é constante.
        try:
            xpath_selector = f"//label[text()='{header}']/following-sibling::input"
            input_element = find_element(driver, By.XPATH, xpath_selector)
            
            TypeText(driver, input_element, str(data_value), description=f"Campo '{header}'")
            
        except Exception as e:
            # Qualquer erro aqui é de SISTEMA (falha de elemento/Selenium).
            raise Exception(f"Erro de automação ao preencher '{header}': {e}")
            
    # 4. Clicar no botão 'Submit'
    try:
        submit_button = find_element(driver, By.XPATH, "//input[@type='submit']", description="Botão Submit")
        Click(driver, submit_button)
    except Exception as e:
        # Erro de Sistema: Falha ao submeter
        raise Exception(f"Falha ao clicar no botão Submit: {e}")

    log_info(f"Formulário submetido com sucesso.")

    # 5. Atualiza métricas (manter o código de registro de métricas simples aqui)
    # ... (Seu código original de atualização de metrics.json pode ser mantido aqui)