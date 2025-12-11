import asyncio
import os
import shutil
from components import hooks
from utils.config import load_config, log_error, log_info, configure_logging

# Importa a função de orquestração do novo módulo
from components.framework.process_loop import run_robot_process 


def _clean_bytecode_artifacts() -> None:
    """Remove diretórios __pycache__ e arquivos .pyc do projeto."""
    base_dir = os.path.dirname(__file__)
    for root, dirs, files in os.walk(base_dir):
        for d in list(dirs):
            if d == '__pycache__':
                shutil.rmtree(os.path.join(root, d), ignore_errors=True)
        for f in files:
            if f.endswith('.pyc'):
                os.remove(os.path.join(root, f))


# 1) Setup inicial (log e limpeza)
try:
    cfg_preview = load_config()
except Exception:
    cfg_preview = {}
if bool(cfg_preview.get("limpar_cache_no_start", True)):
    _clean_bytecode_artifacts()
try:
    configure_logging(cfg_preview.get("nivel_log"))
except Exception as e:
    configure_logging()
    log_error(f"Falha ao configurar nível de log: {e}")


async def main():
    """Ponto de entrada do robô. Inicializa e delega a orquestração."""
    driver = None
    try:
        # 2) Carrega a configuração (completa)
        config = load_config()
        log_info("Configuração carregada.")

        # 3) Inicializa o driver/plataforma (InitAllApplications)
        driver = hooks.open_driver(config)
        if driver is None:
            log_error("Falha ao abrir driver de automação. Encerrando.")
            return

        # 4) DELEGA a orquestração do loop de processo
        await run_robot_process(driver, config)

    finally:
        # 5) Limpeza final (End Process)
        if driver:
            hooks.close_driver(driver) # Fecha driver e Service Bus Client


if __name__ == "__main__":
    asyncio.run(main())