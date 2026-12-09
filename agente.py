# agente.py - Agente de coleta de status do PedroNet
# Coleta o status local do sistema (CPU, memoria e disco) e grava
# o arquivo status.json, lido pelo painel em index.html.
#
# Uso:
#     python agente.py
#     python agente.py --saida status.json
#
# Fontes dos dados:
#   - psutil, quando instalado: CPU, memoria e disco sao medidos
#     no equipamento local e marcados com "tipo": "real".
#   - Sem psutil: o agente usa os / shutil e marca cada valor
#     obtido por fallback com "fonte": "fallback" e, quando o
#     valor nao foi medido, com "tipo": "exemplo". Nenhum valor
#     de fallback e apresentado como medicao real.
#   - Os nos e trabalhos de exemplo mantem "tipo": "exemplo";
#     o no pedronet-recon, medido localmente, tem "tipo": "real".
#
# O agente nao coleta senhas, nao envia arquivos e nao acessa a
# rede. Ele apenas le o estado local e grava status.json.

import argparse
import json
import os
import shutil
import socket
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

FUSO_UTC_MENOS_3 = timezone(timedelta(hours=-3))
ARQUIVO_STATUS = Path(__file__).resolve().parent / "status.json"
BANCO = Path(__file__).resolve().parent / "supercomputador.db"

try:
    import psutil

except ImportError:  # psutil e opcional; o fallback e marcado como tal.
    psutil = None


def agora_utc_menos_3():
    """Data e hora atuais no fuso UTC-3, em formato ISO 8601."""
    return datetime.now(FUSO_UTC_MENOS_3).isoformat(timespec="seconds")


def coletar_recursos():
    """Coleta CPU, memoria e disco do equipamento local."""
    if psutil is not None:
        memoria = psutil.virtual_memory()
        return {
            "cpu_percentual": psutil.cpu_percent(interval=1),
            "cpu_nucleos": psutil.cpu_count(logical=True) or os.cpu_count() or 1,
            "memoria_total_gb": round(memoria.total / (1024 ** 3), 2),
            "memoria_usada_gb": round(memoria.used / (1024 ** 3), 2),
            "memoria_percentual": memoria.percent,
            "tipo": "real",
            "fonte": "psutil",
        }
    # Fallback sem psutil: valores claramente marcados, nunca como reais.
    return {
        "cpu_percentual": None,
        "cpu_nucleos": os.cpu_count() or 1,
        "memoria_total_gb": None,
        "memoria_usada_gb": None,
        "memoria_percentual": None,
        "tipo": "exemplo",
        "fonte": "fallback (psutil nao instalado; instale com pip install psutil)",
    }


def coletar_armazenamento():
    """Mede o disco local com shutil.disk_usage."""
    try:
        uso = shutil.disk_usage("/")
        total_gb = round(uso.total / (1024 ** 3), 2)
        usado_gb = round(uso.used / (1024 ** 3), 2)
        return {
            "total_gb": total_gb,
            "usado_gb": usado_gb,
            "livre_gb": round(uso.free / (1024 ** 3), 2),
            "uso_percentual": round(uso.used / uso.total * 100, 1) if uso.total else 0,
            "caminho": "/",
            "tipo": "real",
            "fonte": "shutil.disk_usage",
        }
    except OSError:
        return {
            "total_gb": None,
            "usado_gb": None,
            "livre_gb": None,
            "uso_percentual": None,
            "caminho": "/",
            "tipo": "exemplo",
            "fonte": "fallback (disco local nao acessivel)",
        }


def listar_trabalhos():
    """Le os trabalhos do banco local; sem banco, usa a lista de exemplo."""
    if BANCO.exists():
        try:
            conexao = sqlite3.connect(BANCO)
            try:
                linhas = conexao.execute(
                    "SELECT titulo, prioridade, status FROM trabalhos ORDER BY id"
                ).fetchall()
            finally:
                conexao.close()
            if linhas:
                return [
                    {
                        "titulo": titulo,
                        "prioridade": prioridade,
                        "status": status,
                        "tipo": "real",
                    }
                    for titulo, prioridade, status in linhas
                ]
        except sqlite3.Error:
            pass
    return [
        {"titulo": "Relatorio mensal de exemplo", "prioridade": "alta", "status": "em execucao", "tipo": "exemplo"},
        {"titulo": "Organizacao de arquivos de exemplo", "prioridade": "media", "status": "em fila", "tipo": "exemplo"},
        {"titulo": "Backup de exemplo", "prioridade": "baixa", "status": "em fila", "tipo": "exemplo"},
    ]


def montar_status():
    """Monta o dicionario completo do status.json."""
    recursos = coletar_recursos()
    armazenamento = coletar_armazenamento()
    return {
        "sistema": "PedroNet",
        "atualizado_em": agora_utc_menos_3(),
        "fuso_horario": "UTC-3 (America/Sao_Paulo)",
        "origem": "agente.py",
        "nos": [
            {
                "nome": "pedronet-recon",
                "host": socket.gethostname(),
                "rack": "Rack A",
                "cpu_nucleos": recursos["cpu_nucleos"],
                "memoria_gb": recursos["memoria_total_gb"],
                "status": "ativo",
                "tipo": "real",
            },
            {"nome": "no-01", "rack": "Rack A", "cpu_nucleos": 32, "memoria_gb": 128, "status": "ativo", "tipo": "exemplo"},
            {"nome": "no-02", "rack": "Rack A", "cpu_nucleos": 32, "memoria_gb": 128, "status": "ativo", "tipo": "exemplo"},
            {"nome": "no-03", "rack": "Rack B", "cpu_nucleos": 64, "memoria_gb": 256, "status": "ativo", "tipo": "exemplo"},
        ],
        "trabalhos": listar_trabalhos(),
        "armazenamento": armazenamento,
        "recursos_locais": recursos,
    }


def main():
    parser = argparse.ArgumentParser(description="Coleta o status local e grava status.json.")
    parser.add_argument("--saida", default=str(ARQUIVO_STATUS), help="Caminho do status.json")
    argumentos = parser.parse_args()
    status = montar_status()
    saida = Path(argumentos.saida)
    saida.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Status atualizado em {status['atualizado_em']} (UTC-3)")
    print(f"Arquivo gravado: {saida}")
    print(f"Nos: {len(status['nos'])} | Trabalhos: {len(status['trabalhos'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
