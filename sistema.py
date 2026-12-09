# Sistema do Supercomputador PedroNet
# Cria ou atualiza o banco local supercomputador.db com as tabelas
# trabalhos e nos. Os registros de exemplo sao inseridos SOMENTE
# quando as tabelas estao vazias e nunca sao duplicados.
# Sem acesso a rede, sem varredura e sem envio de arquivos.
#
# Regra de idempotencia (correcao aplicada em 2026-12-09):
#   1. criar_tabelas() usa CREATE TABLE IF NOT EXISTS.
#   2. inserir_exemplos() verifica a contagem de cada tabela e so
#      insere quando a contagem e zero (tabela vazia).
#   3. Cada registro de exemplo tambem passa por uma verificacao de
#      existencia (SELECT 1 ... WHERE) e e inserido com
#      INSERT OR IGNORE, protegido por UNIQUE em nos.nome e em
#      trabalhos.titulo. Assim, executar o script varias vezes
#      mantem exatamente os mesmos registros.

import sqlite3

BANCO = "supercomputador.db"

# Nos de exemplo: (nome, rack, cpu_nucleos, memoria_gb, status)
NOS_EXEMPLO = [
    ("no-01", "Rack A", 32, 128, "ativo"),
    ("no-02", "Rack A", 32, 128, "ativo"),
    ("no-03", "Rack B", 64, 256, "ativo"),
    ("no-04", "Rack B", 64, 256, "manutencao"),
]

# Trabalhos de exemplo: (titulo, no_id, prioridade, status)
TRABALHOS_EXEMPLO = [
    ("Relatorio mensal de exemplo", 1, "alta", "em execucao"),
    ("Organizacao de arquivos de exemplo", 2, "media", "em fila"),
    ("Backup de exemplo", 3, "baixa", "em fila"),
    ("Resumo de dados de exemplo", 3, "media", "concluido"),
]


def criar_tabelas(conexao):
    """Cria as tabelas nos e trabalhos, se ainda nao existirem."""
    conexao.execute("""
        CREATE TABLE IF NOT EXISTS nos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE,
            rack TEXT NOT NULL,
            cpu_nucleos INTEGER NOT NULL,
            memoria_gb INTEGER NOT NULL,
            status TEXT NOT NULL
        )
    """)
    conexao.execute("""
        CREATE TABLE IF NOT EXISTS trabalhos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL UNIQUE,
            no_id INTEGER NOT NULL,
            prioridade TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (no_id) REFERENCES nos (id)
        )
    """)


def contar_registros(conexao, tabela):
    """Retorna a quantidade de registros de uma tabela."""
    return conexao.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]


def tabela_vazia(conexao, tabela):
    """Retorna True somente quando a tabela nao tem nenhum registro."""
    return contar_registros(conexao, tabela) == 0


def existe_no(conexao, nome):
    """Verificacao de existencia de um no pelo nome."""
    return conexao.execute(
        "SELECT 1 FROM nos WHERE nome = ? LIMIT 1", (nome,)
    ).fetchone() is not None


def existe_trabalho(conexao, titulo):
    """Verificacao de existencia de um trabalho pelo titulo."""
    return conexao.execute(
        "SELECT 1 FROM trabalhos WHERE titulo = ? LIMIT 1", (titulo,)
    ).fetchone() is not None


def inserir_exemplos(conexao):
    """Insere os dados de exemplo SOMENTE se as tabelas estiverem vazias.

    Cada registro ainda passa por verificacao de existencia e por
    INSERT OR IGNORE. Se as tabelas ja tiverem registros, nada e
    inserido e nenhuma duplicacao ocorre, mesmo apos varias execucoes.
    Retorna (nos_inseridos, trabalhos_inseridos).
    """
    nos_inseridos = 0
    trabalhos_inseridos = 0
    if tabela_vazia(conexao, "nos"):
        for no in NOS_EXEMPLO:
            if not existe_no(conexao, no[0]):
                conexao.execute(
                    "INSERT OR IGNORE INTO nos "
                    "(nome, rack, cpu_nucleos, memoria_gb, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    no,
                )
                if conexao.total_changes:
                    nos_inseridos += 1
    if tabela_vazia(conexao, "trabalhos"):
        for trabalho in TRABALHOS_EXEMPLO:
            if not existe_trabalho(conexao, trabalho[0]):
                conexao.execute(
                    "INSERT OR IGNORE INTO trabalhos "
                    "(titulo, no_id, prioridade, status) "
                    "VALUES (?, ?, ?, ?)",
                    trabalho,
                )
                if conexao.total_changes:
                    trabalhos_inseridos += 1
    return nos_inseridos, trabalhos_inseridos


def listar_nos(conexao):
    """Lista todos os nos cadastrados."""
    return conexao.execute("SELECT * FROM nos ORDER BY id").fetchall()


def listar_trabalhos(conexao):
    """Lista todos os trabalhos cadastrados."""
    return conexao.execute("SELECT * FROM trabalhos ORDER BY id").fetchall()


def main():
    conexao = sqlite3.connect(BANCO)
    try:
        criar_tabelas(conexao)
        nos_inseridos, trabalhos_inseridos = inserir_exemplos(conexao)
        conexao.commit()
        print(f"Banco de dados pronto: {BANCO}")
        print(f"Nos de exemplo inseridos nesta execucao: {nos_inseridos}")
        print(f"Trabalhos de exemplo inseridos nesta execucao: {trabalhos_inseridos}")
        print(f"Total de nos: {contar_registros(conexao, 'nos')}")
        print(f"Total de trabalhos: {contar_registros(conexao, 'trabalhos')}")
        for no in listar_nos(conexao):
            print(no)
        for trabalho in listar_trabalhos(conexao):
            print(trabalho)
    finally:
        conexao.close()


if __name__ == "__main__":
    main()
