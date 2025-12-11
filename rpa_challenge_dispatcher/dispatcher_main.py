import pandas as pd
import json
from azure.servicebus import ServiceBusClient, ServiceBusMessage
from pathlib import Path
from typing import Dict, Any, List

# Importa as utilidades de configuração e logging
from .config import load_dispatcher_config, log_info, log_error, SERVICE_BUS_CONN_VAR

# ==============================================================================
# VARIÁVEIS DO DISPATCHER
# ==============================================================================
# O Dispatcher espera o arquivo de dados 'challenge.xlsx' na raiz (um nível acima).
DATA_FILE: Path = Path("../challenge.xlsx") 


def _send_all_data(config: Dict[str, Any], data_list: List[Dict[str, Any]]) -> bool:
    """
    Lógica de envio: Conecta ao Service Bus, gerencia lotes e envia as mensagens.
    Retorna True se todos os itens foram enviados com sucesso, False caso contrário.
    """
    conn_str = config.get("service_bus_connection_str")
    queue_name = config.get("service_bus_queue_name")
    
    if not conn_str:
        return False # A falha já foi logada no config.py

    log_info(f"Conectando e enviando {len(data_list)} mensagens para a fila '{queue_name}'...")
    
    try:
        client = ServiceBusClient.from_connection_string(conn_str)
        with client:
            sender = client.get_queue_sender(queue_name=queue_name)
            
            with sender:
                # Usa lote (batch) para eficiência (Melhor Prática)
                message_batch = sender.get_sender_batch()
                count = 0
                
                for item in data_list:
                    # Converte o dicionário (linha do Excel) para JSON
                    message_body = json.dumps(item)
                    message = ServiceBusMessage(message_body)
                    
                    try:
                        message_batch.add_message(message)
                        count += 1
                        
                    except ValueError:
                        # Lote cheio: Envia o lote atual e inicia um novo
                        sender.send_messages(message_batch)
                        
                        message_batch = sender.get_sender_batch()
                        message_batch.add_message(message)
                        log_info(f"Lote enviado. Próxima mensagem: {count}.")

                # Envia o lote final
                if message_batch:
                    sender.send_messages(message_batch)
                
                log_info(f"✅ Concluído! {count} mensagens enviadas.")
                return True
                
    except Exception as e:
        log_error(f"🚨 ERRO FATAL no Service Bus (falha de rede/autenticação): {e}")
        return False


def main():
    """
    Ponto de entrada do Dispatcher. Controla o FLUXO: Config -> Leitura -> Envio.
    """
    # 1. Carrega Configuração (incluindo a string de conexão)
    config = load_dispatcher_config()
    
    # Interrompe se a string de conexão for nula
    if not config.get("service_bus_connection_str"):
        return
        
    # 2. Valida e Lê o Arquivo de Dados
    if not DATA_FILE.exists():
        log_error(f"ERRO: Arquivo '{DATA_FILE.name}' não encontrado.")
        return

    try:
        # Lê o arquivo e converte para o formato de lista de mensagens
        df = pd.read_excel(DATA_FILE)
        data_to_send = df.to_dict(orient='records')
        
        log_info(f"Leitura de dados concluída. {len(data_to_send)} itens lidos.")

        # 3. Delega o Envio
        success = _send_all_data(config, data_to_send)
        
        if not success:
            log_error("Processo Dispatcher falhou.")
        else:
            log_info("Processo Dispatcher finalizado com sucesso total.")
            
    except Exception as e:
        log_error(f"🚨 ERRO FATAL na leitura ou processamento do arquivo: {e}")


if __name__ == "__main__":
    main()