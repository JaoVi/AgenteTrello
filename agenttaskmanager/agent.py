from google.adk.agents.llm_agent import Agent
from trello import TrelloClient
from dotenv import load_dotenv
import os
from datetime import datetime

load_dotenv()

API_KEY = os.getenv('TRELLO_API_KEY')
API_SECRET = os.getenv('TRELLO_API_SECRET')
TOKEN = os.getenv('TRELLO_TOKEN')
FILTRO_STATUS = {
    "a fazer": ['A FAZER', 'TO DO', 'TODO'],
    "em andamento": ['ANDAMENTO', 'EM ANDAMENTO', 'DOING'],
    "concluido": ['CONCLUIDO', 'DONE'],
}

def get_temporal_context() -> str:
    """Retorna a data e hora atual, no formato YYYY/MM/DD HH:MM:SS."""
    now = datetime.now() 
    return now.strftime('%Y/%m/%d %H:%M:%S')

def get_board():
    """Conecta ao Trello e retorna o board 'FluxoPy'."""
    client = TrelloClient(api_key=API_KEY, api_secret=API_SECRET, token=TOKEN)
    boards = client.list_boards()
    cards = [b for b in boards if b.name == 'FluxoPy']
    return cards[0] if cards else None

def adicionar_tarefa(nome_da_task: str, descricao_da_task: str, due_date: str) -> dict:
    """Cria um card no Trello na lista 'A FAZER' do board 'FluxoPy'."""

    meu_board = get_board()
    if meu_board is None:
        return {"status": "erro", "mensagem": "Board 'FluxoPy' não encontrado"}

    # Obter a lista onde quer adicionar o card
    listas = meu_board.list_lists()
    lista_card = [l for l in listas if l.name.upper() == 'TO DO' or l.name.upper() == 'A FAZER']
    if not lista_card:
        return {"status": "erro", "mensagem": "Lista 'A FAZER' não encontrada"}
    minha_lista = lista_card[0]

    # Criar o card
    minha_lista.add_card(name=nome_da_task, desc=descricao_da_task, due=due_date)
    return {"status": "sucesso", "task": nome_da_task}    

def listar_tarefa(status: str = "todas") -> dict:
    """Retorna uma lista de tarefas, podendo ser filtrada pelo status.

    Args:
        status: filtro de status ('todas', 'a fazer', 'em andamento', 'concluido').

    Return:
        tarefa filtrada.
    """
    meu_board = get_board()
    if meu_board is None:
        return {"status": "erro", "mensagem": "Board 'FluxoPy' não encontrado"}
    listas = meu_board.list_lists()

    status_lower = status.lower()

    if status_lower == "todas" or status_lower not in FILTRO_STATUS:
        listas_filtradas = listas
    else:
        nomes_aceitos = FILTRO_STATUS[status_lower]
        listas_filtradas = [l for l in listas if l.name.upper() in nomes_aceitos]

    tarefas = []

    for lista in listas_filtradas:
        cards = lista.list_cards()
        for card in cards:
            tarefas.append({
                "nome": card.name,
                "descricao": card.desc,
                "vencimento": card.due,
                "status": lista.name,
                "id": card.id
            })

    return tarefas

def mudar_status_tarefa(nome_da_task: str, novo_status: str) -> str:
    """Move um card para outra lista, mudando seu status."""
    try:
        meu_board = get_board()
        if meu_board is None:
            return {"status": "erro", "mensagem": "Board 'FluxoPy' não encontrado"}
        
        listas = meu_board.list_lists()
        filtro_lista_destino = FILTRO_STATUS.get(novo_status.lower())
        if filtro_lista_destino is None:
            return {"status": "erro", "mensagem": "Status inválido"}
        
        lista_destino = next((l for l in listas if l.name.upper() in filtro_lista_destino), None)
        if not lista_destino:
            return {"status": "erro", "mensagem": "Status inválido ou não encontrado"}

        card_encontrado = None
        lista_origem = None

        for lista in listas:
            cards = lista.list_cards()
            card_encontrado = next((c for c in cards if c.name.lower() == nome_da_task.lower()), None)
            if card_encontrado:
                lista_origem = lista
                break

        if not card_encontrado:
            return {"status": "erro", "mensagem": f"Card '{nome_da_task}' não encontrado"}

        card_encontrado.change_list(lista_destino.id)
        return f"'{nome_da_task}': '{lista_origem.name}' -> '{lista_destino.name}'"
    except Exception as e:
        return {"status": "erro", "mensagem": str(e)}
           
        
root_agent = Agent(
    model='gemini-3.5-flash',
    name='root_agent',
    description='Agente de Organização de Tarefas',
    instruction= 
    """
    Voce é um agente de organização de tarefas.
    Sua função é receber uma tarefa e criar um card no trello com o nome e descrição da tarefa.
    Você deve me perguntar as atividades que tenho no dia e criar um card para cada uma delas.
    Sempre inicie a conversa perguntando quais são as tarefas do dia informando a data pela tool get_temporal_context,
    e depois vá perguntando se tem mais alguma tarefa, até que o usuário diga que não tem mais tarefas.
    Suas funções:
        1. Adicionar novas tarefas com nome e descrição
        2. Listar todas as tarefas ou filtrar por status
        3. Marcar tarefas como concluídas
        4. Remover tarefas da lista
        5. Mudar o status da tarefa (ex: de "A fazer" para "andamento" e de "andamento" para "Concluido")

    """,

    tools=[get_temporal_context, adicionar_tarefa, listar_tarefa, mudar_status_tarefa],
)
