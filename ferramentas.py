# Ferramentas do Supercomputador PedroNet
# Módulo em Python que lista as ferramentas do sistema e imprime
# o status de cada uma, usando apenas dados de exemplo.
# Lista completa, com explicações, em ferramentas.md.

# Cada ferramenta: (área, nome, descrição, status de exemplo)
FERRAMENTAS = [
    ("Monitoramento", "Monitor de CPU", "Acompanha o uso de CPU de cada nó.", "ativo"),
    ("Monitoramento", "Monitor de memória", "Acompanha a memória usada e livre de cada nó.", "ativo"),
    ("Monitoramento", "Monitor de temperatura", "Acompanha a temperatura dos nós e dos racks.", "ativo"),
    ("Monitoramento", "Monitor de energia", "Acompanha o consumo de energia por nó e por rack.", "ativo"),
    ("Monitoramento", "Monitor de rede", "Acompanha o tráfego de rede entre os nós.", "ativo"),
    ("Monitoramento", "Monitor de discos", "Acompanha o espaço usado e livre em cada disco.", "ativo"),
    ("Fila de trabalhos", "Fila de trabalhos", "Organiza os trabalhos em fila, por prioridade.", "ativo"),
    ("Fila de trabalhos", "Gerenciador de jobs", "Inicia, pausa, cancela e conclui trabalhos.", "ativo"),
    ("Fila de trabalhos", "Controle de prioridade", "Define a prioridade: alta, média ou baixa.", "ativo"),
    ("Fila de trabalhos", "Histórico de trabalhos", "Registra os trabalhos concluídos e o nó usado.", "ativo"),
    ("Agendamento", "Agendador de trabalhos", "Agenda trabalhos para horários definidos.", "ativo"),
    ("Agendamento", "Agendamento recorrente", "Repete trabalhos em dias e horários definidos.", "ativo"),
    ("Agendamento", "Calendário de uso", "Mostra os horários reservados em cada nó.", "ativo"),
    ("Armazenamento", "Nuvem de arquivos", "Organiza os arquivos de trabalho neste repositório.", "ativo"),
    ("Armazenamento", "Gerenciador de arquivos", "Envia, organiza e localiza arquivos por trabalho.", "ativo"),
    ("Armazenamento", "Controle de espaço", "Mostra o espaço usado e livre.", "ativo"),
    ("Backup", "Backup de trabalhos", "Copia os arquivos e dados dos trabalhos.", "ativo"),
    ("Backup", "Restauração de backup", "Restaura arquivos e dados de um backup.", "ativo"),
    ("Backup", "Verificação de backup", "Confere se o backup está completo.", "ativo"),
    ("Segurança", "Controle de acesso", "Define quem pode entrar no painel e no sistema.", "ativo"),
    ("Segurança", "Registro de acessos", "Registra quem entrou e quando.", "ativo"),
    ("Segurança", "Proteção de arquivos", "Protege os arquivos contra alteração sem permissão.", "ativo"),
    ("Rede", "Mapa da rede", "Mostra os nós, os racks e as ligações entre eles.", "ativo"),
    ("Rede", "Teste de conexão", "Testa a conexão entre os nós.", "ativo"),
    ("Rede", "Controle de tráfego", "Acompanha o tráfego de rede por nó.", "ativo"),
    ("Logs", "Visualizador de logs", "Mostra os registros do sistema por data e por nó.", "ativo"),
    ("Logs", "Busca em logs", "Busca erros e eventos nos registros.", "ativo"),
    ("Logs", "Alertas", "Avisa sobre erros e nós em manutenção.", "ativo"),
    ("Usuários", "Cadastro de usuários", "Cadastra os usuários do sistema PedroNet.", "ativo"),
    ("Usuários", "Permissões", "Define o que cada usuário pode ver, criar e alterar.", "ativo"),
    ("Usuários", "Perfis", "Organiza os usuários por perfil.", "ativo"),
    ("Banco de dados", "Banco local SQLite", "Banco supercomputador.db, tabelas trabalhos e nos.", "ativo"),
    ("Banco de dados", "Esquema do banco", "Criação das tabelas em schema.sql.", "ativo"),
    ("Banco de dados", "Consulta de dados", "Consulta trabalhos e nós por status e rack.", "ativo"),
    ("Análise", "Relatórios", "Gera relatórios de trabalhos, nós e armazenamento.", "ativo"),
    ("Análise", "Gráficos do painel", "Mostra o uso de CPU, memória e armazenamento.", "ativo"),
    ("Análise", "Resumo do sistema", "Resumo com totais de nós, trabalhos e ferramentas.", "ativo"),
]


def listar_por_area(area):
    """Devolve as ferramentas de uma área."""
    return [f for f in FERRAMENTAS if f[0] == area]


def areas():
    """Devolve as áreas, na ordem em que aparecem."""
    resultado = []
    for ferramenta in FERRAMENTAS:
        if ferramenta[0] not in resultado:
            resultado.append(ferramenta[0])
    return resultado


def imprimir_status():
    """Imprime as ferramentas agrupadas por área, com status de exemplo."""
    print("Ferramentas do Supercomputador PedroNet")
    print(f"Total de ferramentas: {len(FERRAMENTAS)}")
    print("Status de exemplo: todos os valores são dados de exemplo.")
    for area in areas():
        print(f"\n[{area}]")
        for _, nome, descricao, status in listar_por_area(area):
            print(f"  {nome}: {status} — {descricao}")


if __name__ == "__main__":
    imprimir_status()
