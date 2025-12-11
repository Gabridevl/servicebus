import asyncio
from typing import Any, Dict
from components import hooks
from utils.config import log_error, log_info
from components.actions.queue import BusinessRuleException


async def _wait_next_cycle(config: Dict[str, Any]) -> None:
    """Aguarda o tempo configurado antes de iniciar o próximo ciclo de processamento."""
    time_to_wait = config.get("wait_time_in_minutes", 2)
    log_info(f"Aguardando {time_to_wait} minutos antes do próximo ciclo...")
    await asyncio.sleep(time_to_wait * 60)


async def run_robot_process(driver: Any, config: Dict[str, Any]):
    """
    Contém a lógica de orquestração do Reframework (o loop principal).
    
    Responsável por gerenciar as fases do ciclo:
    - Verificação de plataforma
    - Login
    - Busca de item (Service Bus)
    - Processamento e tratamento de exceções
    """
    while True:
        # A) Verifica a plataforma
        if not hooks.is_platform_available(driver, config):
            log_error("Plataforma indisponível. Re-tentando inicialização...")
            hooks.close_driver(driver)
            # Tenta reabrir o driver (InitAllApplications)
            driver = hooks.open_driver(config)
            if driver is None:
                log_error("Falha na re-inicialização do driver. Encerrando.")
                break
            continue

        # B) Login (só se necessário/configurado)
        hooks.login(driver, config)

        # C) Inicializa fila (tenta se conectar ao Service Bus)
        if not hooks.init_queue(driver, config):
            log_info("Service Bus não inicializado (falha de conexão ou configuração). Esperando próximo ciclo.")
            hooks.cleanup_before_cycle(config)
            await _wait_next_cycle(config)
            continue

        # D) Busca um item (Get Transaction Data)
        item = hooks.get_next_item(driver, config)
        if item is None:
            log_info("Fila Service Bus vazia. Robô em modo de espera.")
            hooks.cleanup_before_cycle(config)
            await _wait_next_cycle(config)
            continue

        # E) Processa o Item (Process Transaction)
        try:
            await asyncio.sleep(0) # Cede o loop de eventos
            hooks.process_item(item, driver, config) # Processa e COMPLETA a mensagem
        
        except BusinessRuleException as exc: 
            log_error(f"Business Rule Exception: {exc}")
            # Move para DLQ
            hooks.process_item_error_handler(item, driver, config, is_business_rule_exception=True)

        except Exception as exc:
            # Erro de Sistema (Selenium, Network, etc.)
            log_error(f"Erro de Sistema ao processar item: {exc}")
            # Abandona a mensagem para re-tentativa
            hooks.process_item_error_handler(item, driver, config, is_business_rule_exception=False)
            await asyncio.sleep(0)