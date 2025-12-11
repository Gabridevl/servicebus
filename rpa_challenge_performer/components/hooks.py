from typing import Any, Dict, Optional

# Importações de utilidades do projeto
from components.actions.login import perform_login
from components.actions.queue import process_item as process_rpa_challenge_item, BusinessRuleException # <--- NOVO
from components.services.browser import create_driver, is_alive, close
from components.services.selenium_utils import take_screenshot

# IMPORTAÇÕES DO SERVICE BUS CLIENT
from components.actions.service_bus_client import (
    initialize_service_bus,
    close_service_bus,
    fetch_next_item_from_queue,
    complete_message,
    abandon_message,
    dead_letter_message,
)
# ... (open_driver, is_platform_available, login permanecem os mesmos)

def init_queue(driver: Any, config: Dict[str, Any]) -> Optional[object]:
    """Inicializa o Service Bus. Retorna True se a conexão for bem-sucedida."""
    # Chama o novo handler do Service Bus
    return initialize_service_bus(config)


def get_next_item(driver: Any, config: Dict[str, Any]) -> Optional[object]:
    """Obtém próximo item a ser processado (do Service Bus)."""
    # Chama o novo handler do Service Bus
    return fetch_next_item_from_queue(config)


def process_item(item: Any, driver: Any, config: Dict[str, Any]) -> None:
    """Processa um item da fila E finaliza a mensagem em caso de sucesso."""
    
    # 1. Executa a lógica de automação
    process_rpa_challenge_item(item, driver, config) 
    
    # 2. Se a automação não levantou exceção, marca como SUCESSO.
    complete_message()


def process_item_error_handler(item: Any, driver: Any, config: Dict[str, Any], is_business_rule_exception: bool) -> None:
    """
    Hook chamado pelo main.py para lidar com exceções. Finaliza a mensagem no Service Bus.
    """
    capture_error_evidence(driver, config, prefix="process_item_failure")
    
    if is_business_rule_exception:
        # Exceção de Negócio (dado inválido): Não deve re-tentar.
        dead_letter_message(reason="Business Rule Exception: Data processing failed.")
    else:
        # Exceção de Sistema (Selenium, rede): Pode re-tentar.
        abandon_message()


def cleanup_before_cycle(config: Dict[str, Any]) -> None:
    """Limpeza opcional antes do próximo ciclo."""
    return None


def close_driver(driver: Any) -> None:
    """Fecha o driver de automação E o cliente Service Bus com segurança."""
    close(driver)
    close_service_bus()

# ... (capture_error_evidence permanece o mesmo)