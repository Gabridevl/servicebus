# Importações existentes (garanta que as novas estão no topo)
from typing import Any, Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webelement import WebElement # Adicione este import
from utils.config import log_info, log_error # Adicione este import

# --- (O código original de wait_visible, safe_click e take_screenshot permanece) ---
# --- ADICIONE AS FUNÇÕES ABAIXO ---

def find_element(driver: WebDriver, by: By, value: str, timeout: int = 30, description: str = "") -> WebElement:
    """Aguarda e encontra um elemento usando condições explícitas."""
    wait = WebDriverWait(driver, timeout)
    log_info(f"Procurando elemento '{description or value}'...")
    try:
        # Espera que o elemento esteja presente na estrutura DOM
        return wait.until(EC.presence_of_element_located((by, value)))
    except Exception as e:
        log_error(f"Elemento '{description or value}' não encontrado após {timeout}s.")
        raise e


def TypeText(driver: WebDriver, element: WebElement, text: str, description: str = "Campo"):
    """Limpa o campo e digita o texto, garantindo que a interação seja visível."""
    try:
        # Espera até que o elemento esteja visível e clicável antes de interagir
        wait = WebDriverWait(driver, 5) 
        el = wait.until(EC.element_to_be_clickable(element))
        
        el.clear()
        el.send_keys(text)
        log_info(f"Texto digitado em '{description}': '{text}'")
        
    except Exception as e:
        log_error(f"Falha ao digitar texto em '{description}'.")
        raise e


def Click(driver: WebDriver, element: WebElement, description: str = "Botão"):
    """Espera que o elemento esteja clicável e realiza o clique."""
    try:
        wait = WebDriverWait(driver, 5)
        # Espera que o elemento esteja clicável
        el = wait.until(EC.element_to_be_clickable(element))
        
        el.click()
        log_info(f"Clique realizado em '{description}'.")
        
    except Exception as e:
        log_error(f"Falha ao clicar em '{description}'.")
        raise e