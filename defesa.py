"""Defesa cibernética do PedroNet — detecção de intrusão e bloqueio.

Lê arquivos de log de acesso, detecta tentativas repetidas de acesso
com falha, padrões suspeitos, violações de limite de requisições
(rate limit) e endereços IP já presentes na lista de bloqueio
(bloqueio.json). Endereços confirmados como ameaça são incluídos na
lista de bloqueio, cada evento é registrado em logs-defesa.json com
data e hora, IP, padrão detectado e ação tomada, e um relatório em
Markdown é gerado em relatorio-defesa.md.

Uso:
    python defesa.py [--log caminho-do-log] [--relatorio relatorio-defesa.md]

Somente biblioteca padrão do Python. Nenhum dado real de clientes é
lido ou enviado por este módulo.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
ARQUIVO_BLOQUEIO = BASE / "bloqueio.json"
ARQUIVO_LOGS = BASE / "logs-defesa.json"
ARQUIVO_RELATORIO = BASE / "relatorio-defesa.md"

# Limites da defesa (ver regras-firewall.md).
LIMITE_FALHAS = 5              # falhas de acesso antes do bloqueio
JANELA_FALHAS_MINUTOS = 10     # janela para contar as falhas
LIMITE_REQUISICOES_MINUTO = 60  # requisições por minuto por IP
DURACAO_BLOQUEIO_HORAS = 24    # duração padrão do bloqueio

FUSO = timezone(timedelta(hours=-3))  # America/Sao_Paulo

# Padrões suspeitos procurados nas linhas de log e nas requisições.
PADROES_SUSPEITOS = {
    "injecao_sql": re.compile(
        r"(?i)(union\s+select|or\s+1\s*=\s*1|drop\s+table|'\s*or\s*'|;\s*select\s+)"),
    "xss": re.compile(r"(?i)(<script|javascript:|onerror\s*=|onload\s*=)"),
    "travessia_diretorio": re.compile(r"(\.\./|\.\.\\|/etc/passwd|/etc/shadow)"),
    "varredura": re.compile(
        r"(?i)(nmap|nikto|sqlmap|dirbuster|\.env|wp-admin|phpmyadmin|/.git/)"),
    "tentativa_login": re.compile(r"(?i)(failed password|authentication failure|login failed|401|403)"),
    "comando_remoto": re.compile(r"(?i)(\bexec\b|\bsystem\b|\|\s*cat\s|\bcmd=|\bshell\b)"),
}

REGEX_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
REGEX_DATA_LOG = re.compile(r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})")


def agora() -> datetime:
    """Data e hora atuais no fuso de São Paulo."""
    return datetime.now(FUSO)


def carregar_bloqueio() -> dict:
    """Carrega a lista de bloqueio; devolve a estrutura vazia se não existir."""
    if not ARQUIVO_BLOQUEIO.exists():
        return {"versao": 1, "atualizado_em": agora().isoformat(),
                "bloqueados": []}
    try:
        dados = json.loads(ARQUIVO_BLOQUEIO.read_text(encoding="utf-8"))
        dados.setdefault("bloqueados", [])
        return dados
    except (json.JSONDecodeError, OSError):
        return {"versao": 1, "atualizado_em": agora().isoformat(),
                "bloqueados": []}


def salvar_bloqueio(dados: dict) -> None:
    """Grava a lista de bloqueio em bloqueio.json."""
    dados["atualizado_em"] = agora().isoformat()
    dados["total_bloqueados"] = len(dados.get("bloqueados", []))
    ARQUIVO_BLOQUEIO.write_text(
        json.dumps(dados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ip_valido(ip: str) -> bool:
    try:
        ipaddress.ip_address(ip)
        return True
    except ValueError:
        return False


def ip_bloqueado(ip: str, dados: dict | None = None) -> bool:
    """Verifica se um IP está na lista de bloqueio e se o bloqueio ainda vale."""
    dados = dados or carregar_bloqueio()
    for item in dados.get("bloqueados", []):
        if item.get("ip") == ip:
            expiracao = item.get("expiracao")
            if not expiracao:
                return True
            try:
                if datetime.fromisoformat(expiracao) > agora():
                    return True
            except ValueError:
                return True
    return False


def bloquear_ip(ip: str, motivo: str, dados: dict | None = None) -> dict:
    """Inclui um IP na lista de bloqueio (bloqueio.json) e devolve o registro."""
    if not ip_valido(ip):
        raise ValueError(f"IP inválido: {ip}")
    dados = dados if dados is not None else carregar_bloqueio()
    inicio = agora()
    registro = {
        "ip": ip,
        "motivo": motivo,
        "data": inicio.isoformat(),
        "expiracao": (inicio + timedelta(hours=DURACAO_BLOQUEIO_HORAS)).isoformat(),
    }
    bloqueados = dados.setdefault("bloqueados", [])
    for item in bloqueados:
        if item.get("ip") == ip:
            item.update(registro)
            salvar_bloqueio(dados)
            return registro
    bloqueados.append(registro)
    salvar_bloqueio(dados)
    return registro


def carregar_eventos() -> list:
    """Carrega os eventos já registrados em logs-defesa.json."""
    if not ARQUIVO_LOGS.exists():
        return []
    try:
        dados = json.loads(ARQUIVO_LOGS.read_text(encoding="utf-8"))
        return dados if isinstance(dados, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def registrar_evento(ip: str, padrao: str, acao: str,
                     detalhes: str = "") -> dict:
    """Registra um evento de defesa em logs-defesa.json."""
    eventos = carregar_eventos()
    evento = {
        "data_hora": agora().isoformat(),
        "ip": ip,
        "padrao": padrao,
        "acao": acao,
        "detalhes": detalhes,
    }
    eventos.append(evento)
    ARQUIVO_LOGS.write_text(
        json.dumps(eventos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return evento


def detectar_padroes(texto: str) -> list[str]:
    """Devolve os nomes dos padrões suspeitos encontrados em um texto."""
    return [nome for nome, regex in PADROES_SUSPEITOS.items() if regex.search(texto)]


def analisar_log(caminho: Path) -> dict:
    """Analisa um arquivo de log e devolve o resumo da verificação."""
    bloqueio = carregar_bloqueio()
    falhas: defaultdict[str, deque] = defaultdict(deque)
    requisicoes: defaultdict[str, deque] = defaultdict(deque)
    ameacas: list[dict] = []
    total_linhas = 0

    if not caminho.exists():
        registrar_evento("-", "log_ausente",
                         "nenhuma_acao",
                         f"Arquivo de log não encontrado: {caminho.name}")
        return {"total_linhas": 0, "ameacas": [], "ips_bloqueados": [],
                "falhas_por_ip": {}, "log_ausente": True}

    for linha in caminho.read_text(encoding="utf-8", errors="ignore").splitlines():
        total_linhas += 1
        ips = REGEX_IP.findall(linha)
        if not ips:
            continue
        ip = ips[0]
        marca = REGEX_DATA_LOG.search(linha)
        momento = (datetime.fromisoformat(marca.group(1)).replace(tzinfo=FUSO)
                   if marca else agora())
        padroes = detectar_padroes(linha)

        # 1) Tentativas repetidas de acesso com falha.
        if "tentativa_login" in padroes:
            falhas[ip].append(momento)
            while falhas[ip] and (momento - falhas[ip][0]) > timedelta(minutes=JANELA_FALHAS_MINUTOS):
                falhas[ip].popleft()
            if len(falhas[ip]) >= LIMITE_FALHAS and not ip_bloqueado(ip, bloqueio):
                bloquear_ip(ip, f"{len(falhas[ip])} falhas de acesso em "
                              f"{JANELA_FALHAS_MINUTOS} minutos", bloqueio)
                registrar_evento(ip, "falhas_repetidas_de_acesso", "bloqueado",
                                 f"{len(falhas[ip])} falhas em {JANELA_FALHAS_MINUTOS} minutos")
                ameacas.append({"ip": ip, "padrao": "falhas_repetidas_de_acesso",
                                "acao": "bloqueado"})

        # 2) Violação de limite de requisições (rate limit).
        requisicoes[ip].append(momento)
        while requisicoes[ip] and (momento - requisicoes[ip][0]) > timedelta(minutes=1):
            requisicoes[ip].popleft()
        if len(requisicoes[ip]) > LIMITE_REQUISICOES_MINUTO and not ip_bloqueado(ip, bloqueio):
            bloquear_ip(ip, f"Rate limit excedido: {len(requisicoes[ip])} "
                          f"requisições em 1 minuto", bloqueio)
            registrar_evento(ip, "violacao_rate_limit", "bloqueado",
                             f"{len(requisicoes[ip])} requisições em 1 minuto")
            ameacas.append({"ip": ip, "padrao": "violacao_rate_limit",
                            "acao": "bloqueado"})

        # 3) Padrões suspeitos e IPs já conhecidos na lista de bloqueio.
        for padrao in padroes:
            if padrao == "tentativa_login":
                continue
            if ip_bloqueado(ip, bloqueio):
                registrar_evento(ip, padrao, "negado_ip_bloqueado",
                                 "IP já estava na lista de bloqueio")
                ameacas.append({"ip": ip, "padrao": padrao,
                                "acao": "negado_ip_bloqueado"})
            else:
                bloquear_ip(ip, f"Padrão suspeito detectado: {padrao}", bloqueio)
                registrar_evento(ip, padrao, "bloqueado",
                                 f"Padrão suspeito detectado: {padrao}")
                ameacas.append({"ip": ip, "padrao": padrao, "acao": "bloqueado"})

    return {
        "total_linhas": total_linhas,
        "ameacas": ameacas,
        "ips_bloqueados": [item["ip"] for item in bloqueio.get("bloqueados", [])],
        "falhas_por_ip": {ip: len(fila) for ip, fila in falhas.items() if fila},
        "log_ausente": False,
    }


def gerar_relatorio(resumo: dict, caminho: Path = ARQUIVO_RELATORIO) -> Path:
    """Gera relatorio-defesa.md com o resultado da verificação."""
    data = agora()
    ameacas = resumo.get("ameacas", [])
    por_padrao = Counter(a["padrao"] for a in ameacas)
    bloqueados = resumo.get("ips_bloqueados", [])
    linhas = [
        "# Relatório de Defesa Cibernética — PedroNet",
        "",
        f"**Data da verificação:** {data.strftime('%d/%m/%Y %H:%M')} (America/Sao_Paulo)",
        "",
        "## Resumo",
        "",
        f"- Linhas de log analisadas: {resumo.get('total_linhas', 0)}",
        f"- Ameaças detectadas: {len(ameacas)}",
        f"- IPs bloqueados atualmente: {len(bloqueados)}",
        "",
        "## Ameaças por padrão",
        "",
    ]
    if por_padrao:
        linhas += [f"- {padrao}: {total}" for padrao, total in por_padrao.items()]
    else:
        linhas.append("- Nenhuma ameaça detectada nesta verificação.")
    linhas += ["", "## IPs bloqueados", ""]
    if bloqueados:
        linhas += [f"- `{ip}`" for ip in bloqueados]
    else:
        linhas.append("- Nenhum IP bloqueado no momento.")
    linhas += [
        "", "## Ações tomadas", "",
        "- IPs com falhas repetidas de acesso ou violação de rate limit "
        "foram incluídos em `bloqueio.json`.",
        "- Cada evento foi registrado em `logs-defesa.json` com data e hora, "
        "IP, padrão detectado e ação tomada.",
        "", "## Observação", "",
        "Este relatório registra a lógica de defesa e as regras do sistema "
        "PedroNet. O GitHub Pages, por si só, não executa um firewall ativo "
        "nem bloqueia um ataque real em tempo real: o bloqueio em tempo real "
        "exige um servidor real com estas regras aplicadas "
        "(ver `regras-firewall.md`).",
        "",
    ]
    caminho.write_text("\n".join(linhas), encoding="utf-8")
    return caminho


def executar_verificacao_defesa(caminho_log: str | None = None) -> dict:
    """Executa uma verificação completa de defesa.

    Usada por `agente-ia.py` em sua verificação. Devolve um resumo com
    data da verificação, ameaças encontradas e IPs bloqueados.
    """
    log = Path(caminho_log) if caminho_log else BASE / "logs-acesso.log"
    resumo = analisar_log(log)
    gerar_relatorio(resumo)
    return {
        "data_hora": agora().isoformat(),
        "linhas_analisadas": resumo.get("total_linhas", 0),
        "ameacas_encontradas": len(resumo.get("ameacas", [])),
        "ips_bloqueados": resumo.get("ips_bloqueados", []),
        "ameacas": resumo.get("ameacas", []),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Defesa cibernética do PedroNet.")
    parser.add_argument("--log", default=None, help="Arquivo de log de acesso a analisar.")
    parser.add_argument("--relatorio", default=str(ARQUIVO_RELATORIO),
                        help="Arquivo do relatório gerado.")
    args = parser.parse_args()
    resumo = executar_verificacao_defesa(args.log)
    if args.relatorio != str(ARQUIVO_RELATORIO):
        gerar_relatorio({"total_linhas": resumo["linhas_analisadas"],
                         "ameacas": resumo["ameacas"],
                         "ips_bloqueados": resumo["ips_bloqueados"]},
                        Path(args.relatorio))
    print(f"Verificação de defesa concluída em {resumo['data_hora']}.")
    print(f"Linhas analisadas: {resumo['linhas_analisadas']}")
    print(f"Ameaças encontradas: {resumo['ameacas_encontradas']}")
    print(f"IPs bloqueados: {len(resumo['ips_bloqueados'])}")


if __name__ == "__main__":
    main()
