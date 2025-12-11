from typing import Any, Dict, Optional
import json
from azure.servicebus import ServiceBusClient, ServiceBusReceiver, ServiceBusMessage
from utils.config import log_info, log_error

# Variáveis globais para manter o estado da conexão e da mensagem em processamento
_service_bus_client: Optional[ServiceBusClient] = None
_current_receiver: Optional[ServiceBusReceiver] = None
_current_message: Optional[ServiceBusMessage] = None

# ==============================================================================
# 1. INICIALIZAÇÃO / FECHAMENTO (InitAllApplications / CloseAllApplications)
# ==============================================================================

def initialize_service_bus(config: Dict[str, Any]) -> bool:
    """Cria o ServiceBusClient. Retorna True se a conexão for bem-sucedida."""
    global _service_bus_client
    
    conn_str = config.get("service_bus_connection_str")
    
    # Prática de resiliência: se o parâmetro não estiver configurado, retorna False.
    if not conn_str:
        log_error("A string de conexão do Service Bus está vazia ou ausente. Iniciando em modo inativo.")
        return False
        
    try:
        _service_bus_client = ServiceBusClient.from_connection_string(conn_str)
        log_info("Cliente Service Bus inicializado com sucesso (conexão pronta).")
        return True
    except Exception as e:
        log_error(f"Falha ao criar Service Bus Client. Verifique a chave de conexão: {e}")
        _service_bus_client = None
        return False


def close_service_bus() -> None:
    """Fecha o ServiceBusClient ao final do ciclo de vida do robô."""
    global _service_bus_client
    if _service_bus_client:
        try:
            _service_bus_client.close()
            log_info("Cliente Service Bus fechado.")
        except Exception as e:
            log_error(f"Erro ao fechar Service Bus Client: {e}")
        finally:
            _service_bus_client = None


# ==============================================================================
# 2. CONSUMO DE MENSAGENS (Get Transaction Data)
# ==============================================================================

def fetch_next_item_from_queue(config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Recebe uma única mensagem da fila com PeekLock."""
    global _current_receiver, _current_message
    
    if not _service_bus_client:
        return None
        
    queue_name = config.get("service_bus_queue_name")
    
    # Se houver uma mensagem anterior não finalizada, abandona (defensivo)
    if _current_message:
        abandon_message()
    
    _current_receiver = None
    _current_message = None

    try:
        # Usa o 'with' para garantir que o receptor seja fechado após o receive
        receiver = _service_bus_client.get_queue_receiver(queue_name=queue_name, max_wait_time=5)
        
        with receiver:
            messages = receiver.receive_messages(max_messages=1)
            
            if not messages:
                log_info("Fila Service Bus vazia.")
                return None
            
            message = messages[0]
            
            # Converte a mensagem em string e depois em dicionário Python
            message_data = json.loads(str(message.body))
            
            # Armazena a mensagem e o receptor para a fase de finalização
            _current_receiver = receiver
            _current_message = message
            
            log_info(f"Mensagem recebida e bloqueada (PeekLock). SequenceNumber: {message.sequence_number}")
            return message_data
            
    except Exception as e:
        log_error(f"Erro ao receber mensagem do Service Bus: {e}")
        return None

# ==============================================================================
# 3. FINALIZAÇÃO (End Transaction)
# ==============================================================================

def complete_message() -> None:
    """Sucesso: Completa a mensagem, liberando o lock e removendo-a da fila."""
    global _current_receiver, _current_message
    
    if _current_receiver and _current_message:
        try:
            _current_receiver.complete_message(_current_message)
            log_info("Mensagem Service Bus completada (Success).")
        except Exception as e:
            log_error(f"Erro ao completar mensagem: {e}")
        finally:
            _current_receiver = None
            _current_message = None


def abandon_message() -> None:
    """Erro de Sistema: Abandona a mensagem, liberando o lock para re-tentativa."""
    global _current_receiver, _current_message
    
    if _current_receiver and _current_message:
        try:
            _current_receiver.abandon_message(_current_message) 
            log_info("Mensagem Service Bus abandonada para re-tentativa (System Exception).")
        except Exception as e:
            log_error(f"Erro ao abandonar mensagem: {e}")
        finally:
            _current_receiver = None
            _current_message = None


def dead_letter_message(reason: str) -> None:
    """Erro de Negócio: Move a mensagem para a Dead-Letter Queue."""
    global _current_receiver, _current_message

    if _current_receiver and _current_message:
        try:
            _current_receiver.dead_letter_message(_current_message, reason=reason)
            log_error(f"Mensagem Service Bus movida para Dead-Letter Queue (Business Rule Exception). Motivo: {reason}")
        except Exception as e:
            log_error(f"Erro ao mover mensagem para DLQ: {e}")
        finally:
            _current_receiver = None
            _current_message = None