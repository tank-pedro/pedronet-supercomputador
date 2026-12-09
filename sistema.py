# Sistema do Supercomputador PedroNet
# Cria ou atualiza o banco local supercomputador.db com as tabelas
# trabalhos e nos, usando apenas dados de exemplo inventados.
# Sem acesso à rede, sem varredura e sem envio de arquivos.

import sqlite3

BANCO = "supercomputador.db"

# Nós de exemplo: (nome, rack, cpu_nucleos, memoria_gb, status)
NOS_EXEMPLO = [
    ("no-01", "Rack A", 32, 128, "ativo"),
    ("no-02", "Rack A", 32, 128, "ativo"),
    ("no-03", "Rack B", 64, 256, "ativo"),
    ("no-04", "Rack B", 64, 256, "manutenção"),
]

# Trabalhos de exemplo: (titulo, no_id, prioridade, status)
TRABALHOS_EXEMPLO = [
    ("Relatório mensal de exemplo", 1, "alta", "em execução"),
    ("Organização de arquivos de exemplo", 2, "média", "em fila"),
    ("Backup de exemplo", 3, "baixa", "em fila"),
    ("Resumo de dados de exemplo", 3, "média", "concluído"),
]


def criar_tabelas(conexao):
    """Cria as tabelas nos e trabalhos, se ainda não existirem."""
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
            titulo TEXT NOT NULL,
            no_id INTEGER NOT NULL,
            prioridade TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (no_id) REFERENCES nos (id)
        )
    """)


def inserir_exemplos(conexao):
    """Insere apenas os dados de exemplo, sem duplicar os já existentes."""
    for no in NOS_EXEMPLO:
        conexao.execute(
            "INSERT OR IGNORE INTO nos (nome, rack, cpu_nucleos, memoria_gb, status)"
            " VALUES (?, ?, ?, ?, ?)",
            no,
        )
    for trabalho in TRABALHOS_EXEMPLO:
        conexao.execute(
            "INSERT INTO trabalhos (titulo, no_id, prioridade, status)"
            " VALUES (?, ?, ?, ?)",
            trabalho,
        )


def resumo(conexao):
    """Imprime um resumo do banco local."""
    total_nos = conexao.execute("SELECT COUNT(*) FROM nos").fetchone()[0]
    total_trabalhos = conexao.execute("SELECT COUNT(*) FROM trabalhos").fetchone()[0]
    print(f"Supercomputador PedroNet — banco local: {BANCO}")
    print(f"Nós: {total_nos}")
    print(f"Trabalhos: {total_trabalhos}")
    print("Trabalhos por status:")
    for status, total in conexao.execute(
        "SELECT status, COUNT(*) FROM trabalhos GROUP BY status"
    ):
        print(f"  {status}: {total}")


def main():
    conexao = sqlite3.connect(BANCO)
    try:
        criar_tabelas(conexao)
        inserir_exemplos(conexao)
        conexao.commit()
        resumo(conexao)
    finally:
        conexao.close()


if __name__ == "__main__":
    main()
