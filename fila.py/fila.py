# fila.py - Fila de trabalhos do PedroNet (SQLite)
#
# Estados: "na fila", "em execucao", "concluido", "falhou" e "cancelado".
# Prioridades: "alta" (1), "media" (2) e "baixa" (3). A execucao
# segue a ordem: maior prioridade primeiro e, dentro da mesma
# prioridade, o trabalho mais antigo primeiro (FIFO).
#
# Cada trabalho tem contador de tentativas (tentativas) e limite de
# tentativas (max_tentativas). Quando uma execucao falha e ainda ha
# tentativas, o trabalho volta para "na fila"; quando o limite e
# atingido, o estado passa a "falhou". A funcao cancelar() marca o
# trabalho como "cancelado" e ele nao e mais executado.
#
# Uso:
#     python fila.py adicionar "Titulo do trabalho" --prioridade alta
#     python fila.py listar
#     python fila.py executar
#     python fila.py cancelar 1
#
# A fila e persistida em fila.db (SQLite), no mesmo diretorio.

import argparse
import sqlite3
import time
from pathlib import Path

BANCO = Path(__file__).resolve().parent / "fila.db"

ESTADOS = ("na fila", "em execucao", "concluido", "falhou", "cancelado")
PRIORIDADES = {"alta": 1, "media": 2, "baixa": 3}


def conectar():
    conexao = sqlite3.connect(BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao


def criar_tabela(conexao):
    conexao.execute("""
        CREATE TABLE IF NOT EXISTS fila (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            prioridade TEXT NOT NULL DEFAULT 'media',
            prioridade_valor INTEGER NOT NULL DEFAULT 2,
            estado TEXT NOT NULL DEFAULT 'na fila',
            tentativas INTEGER NOT NULL DEFAULT 0,
            max_tentativas INTEGER NOT NULL DEFAULT 3,
            criado_em TEXT NOT NULL DEFAULT (datetime('now')),
            atualizado_em TEXT NOT NULL DEFAULT (datetime('now')),
            erro TEXT
        )
    """)
    conexao.commit()


def adicionar(titulo, prioridade="media", max_tentativas=3):
    """Adiciona um trabalho a fila e retorna o seu id."""
    if prioridade not in PRIORIDADES:
        raise ValueError(f"Prioridade invalida: {prioridade}. Use alta, media ou baixa.")
    with conectar() as conexao:
        criar_tabela(conexao)
        cursor = conexao.execute(
            "INSERT INTO fila (titulo, prioridade, prioridade_valor, max_tentativas) "
            "VALUES (?, ?, ?, ?)",
            (titulo, prioridade, PRIORIDADES[prioridade], max_tentativas),
        )
        return cursor.lastrowid


def listar(estado=None):
    """Lista os trabalhos, opcionalmente filtrados por estado."""
    with conectar() as conexao:
        criar_tabela(conexao)
        if estado:
            return conexao.execute(
                "SELECT * FROM fila WHERE estado = ? "
                "ORDER BY prioridade_valor, criado_em, id",
                (estado,),
            ).fetchall()
        return conexao.execute(
            "SELECT * FROM fila ORDER BY prioridade_valor, criado_em, id"
        ).fetchall()


def proximo():
    """Retorna o proximo trabalho "na fila", na ordem de execucao."""
    with conectar() as conexao:
        criar_tabela(conexao)
        return conexao.execute(
            "SELECT * FROM fila WHERE estado = 'na fila' "
            "ORDER BY prioridade_valor, criado_em, id LIMIT 1"
        ).fetchone()


def cancelar(trabalho_id):
    """Cancela um trabalho. Retorna True quando o trabalho existia."""
    with conectar() as conexao:
        criar_tabela(conexao)
        cursor = conexao.execute(
            "UPDATE fila SET estado = 'cancelado', atualizado_em = datetime('now') "
            "WHERE id = ? AND estado IN ('na fila', 'em execucao')",
            (trabalho_id,),
        )
        return cursor.rowcount > 0


def _marcar(conexao, trabalho_id, estado, erro=None, incrementar_tentativa=False):
    if incrementar_tentativa:
        conexao.execute(
            "UPDATE fila SET estado = ?, erro = ?, tentativas = tentativas + 1, "
            "atualizado_em = datetime('now') WHERE id = ?",
            (estado, erro, trabalho_id),
        )
    else:
        conexao.execute(
            "UPDATE fila SET estado = ?, erro = ?, atualizado_em = datetime('now') "
            "WHERE id = ?",
            (estado, erro, trabalho_id),
        )


def executar_um(funcao_execucao=None):
    """Executa o proximo trabalho da fila, em ordem.

    funcao_execucao(trabalho) e chamada para o trabalho; se ela
    levantar uma excecao, a tentativa e registrada e o trabalho
    volta para a fila ate o limite de tentativas. Retorna o id do
    trabalho executado, ou None quando a fila esta vazia.
    """
    trabalho = proximo()
    if trabalho is None:
        return None
    trabalho_id = trabalho["id"]
    with conectar() as conexao:
        criar_tabela(conexao)
        _marcar(conexao, trabalho_id, "em execucao")
        conexao.commit()
        try:
            if funcao_execucao is not None:
                funcao_execucao(dict(trabalho))
            else:
                time.sleep(0.1)  # Execucao padrao: processamento local.
            _marcar(conexao, trabalho_id, "concluido")
        except Exception as erro:  # noqa: BLE001 - a falha e registrada na fila.
            tentativas = trabalho["tentativas"] + 1
            if tentativas >= trabalho["max_tentativas"]:
                _marcar(conexao, trabalho_id, "falhou", erro=str(erro), incrementar_tentativa=True)
            else:
                _marcar(conexao, trabalho_id, "na fila", erro=str(erro), incrementar_tentativa=True)
        conexao.commit()
    return trabalho_id


def executar_todos(funcao_execucao=None):
    """Executa todos os trabalhos "na fila", um por vez, em ordem."""
    executados = []
    while True:
        trabalho_id = executar_um(funcao_execucao)
        if trabalho_id is None:
            break
        executados.append(trabalho_id)
    return executados


def main():
    parser = argparse.ArgumentParser(description="Fila de trabalhos do PedroNet.")
    sub = parser.add_subparsers(dest="comando", required=True)
    adicionar_parser = sub.add_parser("adicionar", help="Adiciona um trabalho a fila.")
    adicionar_parser.add_argument("titulo")
    adicionar_parser.add_argument("--prioridade", default="media", choices=list(PRIORIDADES))
    adicionar_parser.add_argument("--max-tentativas", type=int, default=3)
    sub.add_parser("listar", help="Lista os trabalhos da fila.")
    sub.add_parser("executar", help="Executa os trabalhos da fila, em ordem.")
    cancelar_parser = sub.add_parser("cancelar", help="Cancela um trabalho.")
    cancelar_parser.add_argument("id", type=int)
    argumentos = parser.parse_args()
    if argumentos.comando == "adicionar":
        trabalho_id = adicionar(argumentos.titulo, argumentos.prioridade, argumentos.max_tentativas)
        print(f"Trabalho {trabalho_id} adicionado a fila (prioridade {argumentos.prioridade}).")
    elif argumentos.comando == "listar":
        for trabalho in listar():
            print(f"#{trabalho['id']} [{trabalho['estado']}] ({trabalho['prioridade']}) "
                  f"{trabalho['titulo']} - tentativas: {trabalho['tentativas']}/{trabalho['max_tentativas']}")
    elif argumentos.comando == "executar":
        executados = executar_todos()
        print(f"Trabalhos executados: {executados if executados else 'nenhum na fila'}")
    elif argumentos.comando == "cancelar":
        if cancelar(argumentos.id):
            print(f"Trabalho {argumentos.id} cancelado.")
        else:
            print(f"Trabalho {argumentos.id} nao encontrado ou ja finalizado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
