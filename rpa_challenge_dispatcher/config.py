import os
import logging
from typing import Dict, Any

# --- Setup de Logging Básico ---
# Configura o logger para imprimir mensagens na console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log_info = logging.info
log_error = logging.error

# --- Constantes do Serviço ---
# Variável de ambiente esperada para a string de conexão (Melhor Prática)
SERVICE_BUS_CONN_VAR = "AZURE_SERVICE_BUS_CONNECTION_STR"


def load_dispatcher_config() -> Dict[str, Any]:
    """
    Carrega as configurações do Dispatcher. 
    A string de conexão é lida de uma variável de ambiente.
    """
    
    # 1. Carrega a string de conexão (Segurança em primeiro lugar)
    conn_str = os.environ.get(SERVICE_BUS_CONN_VAR)
    
    # 2. Define o nome da fila (Valor constante, mas pode ser sobreescrito por ENV)
    queue_name = os.environ.get("RPA_QUEUE_NAME") or "rpa-challenge-queue"
    
    if not conn_str:
        log_error(f"⚠️ ALERTA: Variável de ambiente '{SERVICE_BUS_CONN_VAR}' não configurada.")
        log_error("O Dispatcher NÃO CONSEGUIRÁ se conectar ao Azure Service Bus.")

    config = {
        "service_bus_connection_str": conn_str,
        "service_bus_queue_name": queue_name,
    }
    
    return config