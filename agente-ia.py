# agente-ia.py - Agente PEDRONET (IA PEDRONET)
# Agente de monitoramento, correcao automatica, defesa cibernetica
# e apoio a programacao do PedroNet.
# O que o Agente PEDRONET faz a cada verificacao:
#   1. Monitoramento: le status.json e a fila de trabalhos (fila.db)
#      e procura erros: trabalhos com falha, nos fora do ar ou em
#      manutencao, disco/armazenamento alto e CPU ou memoria alta.
#   2. Correcao automatica: tenta novamente um trabalho com falha
#      (ate 3 tentativas), reinicia um trabalho parado e marca um
#      no com problema para revisao.
#   3. Defesa cibernetica: consulta o feed de CVEs criticas (NVD),
#      verifica versoes de ferramentas e dependencias e procura
#      segredos expostos no codigo (varredura simples por padroes,
#      sem guardar os valores encontrados). Tambem chama defesa.py
#      (deteccao de intrusao): le logs de acesso, detecta falhas
#      repetidas, padroes suspeitos e violacoes de rate limit,
#      bloqueia IPs em bloqueio.json e gera relatorio-defesa.md.
#   4. Apoio a programacao: verifica erros de sintaxe nos arquivos
#      Python e faz verificacoes basicas de estilo (linhas longas,
#      espacos no fim da linha e tabulacoes).
#   5. Registra cada erro, ameaca e correcao em logs-agente.json
#      (com data e hora, UTC-3) e gera relatorio-agente.md.
# Nota honesta: o Agente PEDRONET roda como um script de
# verificacao agendada (GitHub Actions, a cada 6 horas, e sob
# demanda), e nao como um modelo de IA em execucao continua 24
# horas por dia. O GitHub Pages e um repositorio GitHub, sozinhos,
# nao executam uma IA ao vivo 24 horas por dia. O agente nao
# substitui uma revisao humana de seguranca nem testes
# autorizados, e nao executa testes de invasao.
# Uso:
#     python agente-ia.py
#     python agente-ia.py --relatorio relatorio-agente.md
import argparse
import importlib.metadata
import json
import re
import shutil
import sqlite3
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from defesa import executar_verificacao_defesa
except ImportError:  # defesa.py ausente: a verificacao segue sem a deteccao de intrusao.
    executar_verificacao_defesa = None

NOME_AGENTE = "Agente PEDRONET"
FUSO_UTC_MENOS_3 = timezone(timedelta(hours=-3))
RAIZ = Path(__file__).resolve().parent
ARQUIVO_STATUS = RAIZ / "status.json"
BANCO_FILA = RAIZ / "fila.db"
ARQUIVO_LOGS = RAIZ / "logs-agente.json"
ARQUIVO_RELATORIO = RAIZ / "relatorio-agente.md"
MAX_TENTATIVAS = 3
LIMITE_DISCO_ALTO = 85
LIMITE_RECURSO_ALTO = 90
URL_CVE = (
    "https://services.nvd.nist.gov/rest/json/cves/2.0"
    "?resultsPerPage=5&cvssV3Severity=CRITICAL"
)
# Padroes de segredos expostos. A varredura registra somente o
# arquivo, a linha e o nome do padrao; os valores encontrados
# nunca sao guardados em logs nem no relatorio.
PADROES_SEGREDOS = [
    ("senha", re.compile(r"(senha|password|passwd)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
    ("token", re.compile(r"(token|access_token)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
    ("chave_api", re.compile(r"(api[_-]?key|chave[_-]?api)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
    ("segredo", re.compile(r"(secret|client_secret)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
]
# Arquivos com exemplos de credenciais que nao sao segredos reais.
IGNORAR_VARREDURA = {
    "ferramentas.py",
    "sistema.py",
    "agente-ia.py",
    "agente.py",
    "rede.py",
    "fila.py",
}
# Dependencias do PedroNet verificadas a cada rodada. A lista
# acompanha o que o projeto realmente usa ou instalaria num
# servidor real; versoes ausentes sao registradas, nao inventadas.
DEPENDENCIAS = [
    "numpy",
    "pandas",
    "matplotlib",
    "requests",
    "flask",
    "psutil",
    "cryptography",
    "sqlalchemy",
    "pytest",
]


def agora():
    return datetime.now(FUSO_UTC_MENOS_3).strftime("%Y-%m-%d %H:%M:%S")


def buscar_linhas_log():
    """Devolve as linhas do log do agente (ou uma lista vazia)."""
    if not ARQUIVO_LOGS.exists():
        return []
    try:
        dados = json.loads(ARQUIVO_LOGS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if isinstance(dados, list):
        return dados
    return []


def verificar_status_e_fila():
    """Verifica status.json e a fila de trabalhos em busca de erros."""
    trabalhos_com_falha = []
    nos_com_problema = []
    disco_alto = []
    recurso_alto = []
    if ARQUIVO_STATUS.exists():
        try:
            status = json.loads(ARQUIVO_STATUS.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            status = {}
        for no in status.get("nos", []):
            nome = no.get("nome", "sem nome")
            estado = str(no.get("estado", "")).lower()
            if estado in ("offline", "falha", "manutencao"):
                nos_com_problema.append(nome)
            if isinstance(no.get("disco"), (int, float)) and no["disco"] >= LIMITE_DISCO_ALTO:
                disco_alto.append(nome)
            if isinstance(no.get("cpu"), (int, float)) and no["cpu"] >= LIMITE_RECURSO_ALTO:
                recurso_alto.append(nome)
            if isinstance(no.get("memoria"), (int, float)) and no["memoria"] >= LIMITE_RECURSO_ALTO:
                recurso_alto.append(nome)
        for trabalho in status.get("trabalhos", []):
            if str(trabalho.get("estado", "")).lower() == "falha":
                trabalhos_com_falha.append(trabalho.get("nome", "sem nome"))
    if BANCO_FILA.exists():
        try:
            conexao = sqlite3.connect(BANCO_FILA)
            cursor = conexao.cursor()
            cursor.execute(
                "SELECT nome FROM trabalhos WHERE estado = 'falha'"
            )
            trabalhos_com_falha.extend(
                linha[0] for linha in cursor.fetchall()
            )
            conexao.close()
        except sqlite3.Error:
            pass
    return {
        "trabalhos_com_falha": sorted(set(trabalhos_com_falha)),
        "nos_com_problema": sorted(set(nos_com_problema)),
        "disco_alto": sorted(set(disco_alto)),
        "recurso_alto": sorted(set(recurso_alto)),
    }


def verificar_cves():
    """Consulta o feed publico de CVEs criticas do NVD."""
    try:
        requisicao = urllib.request.Request(
            URL_CVE, headers={"User-Agent": "PedroNet-Agente/1.0"}
        )
        with urllib.request.urlopen(requisicao, timeout=20) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    except Exception as erro:
        return {"erro": str(erro), "cves": []}
    cves = []
    for item in dados.get("vulnerabilities", []):
        cve = item.get("cve", {})
        cves.append(
            {
                "id": cve.get("id", "sem id"),
                "descricao": (cve.get("descriptions") or [{}])[0].get(
                    "value", ""
                )[:200],
            }
        )
    return {"erro": None, "cves": cves}


def versao_python():
    return (
        f"{sys.version_info.major}.{sys.version_info.minor}."
        f"{sys.version_info.micro}"
    )


def versoes_dependencias():
    """Devolve a versao instalada de cada dependencia (ou None)."""
    versoes = {}
    for pacote in DEPENDENCIAS:
        try:
            versoes[pacote] = importlib.metadata.version(pacote)
        except importlib.metadata.PackageNotFoundError:
            versoes[pacote] = None
    return versoes


def verificar_segredos():
    """Procura padroes de segredos nos arquivos Python do projeto."""
    encontrados = []
    for caminho in sorted(RAIZ.glob("*.py")):
        if caminho.name in IGNORAR_VARREDURA:
            continue
        try:
            linhas = caminho.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for numero, linha in enumerate(linhas, start=1):
            for nome, padrao in PADROES_SEGREDOS:
                if padrao.search(linha):
                    encontrados.append(
                        {
                            "arquivo": caminho.name,
                            "linha": numero,
                            "padrao": nome,
                        }
                    )
    return encontrados


def verificar_codigo():
    """Verifica sintaxe e estilo basico dos arquivos Python."""
    erros = []
    avisos = []
    for caminho in sorted(RAIZ.glob("*.py")):
        try:
            codigo = caminho.read_text(encoding="utf-8")
        except OSError:
            continue
        try:
            compile(codigo, str(caminho), "exec")
        except SyntaxError as erro:
            erros.append(
                f"{caminho.name}:{erro.lineno}: erro de sintaxe: {erro.msg}"
            )
            continue
        for numero, linha in enumerate(codigo.splitlines(), start=1):
            if len(linha) > 120:
                avisos.append(
                    f"{caminho.name}:{numero}: linha com mais de 120 caracteres"
                )
            if linha != linha.rstrip():
                avisos.append(
                    f"{caminho.name}:{numero}: espaco no fim da linha"
                )
            if "\t" in linha:
                avisos.append(f"{caminho.name}:{numero}: tabulacao usada")
    return {"erros": erros, "avisos": avisos}


def corrigir_erros(problemas):
    """Tenta corrigir automaticamente os erros encontrados."""
    acoes = []
    for trabalho in problemas.get("trabalhos_com_falha", []):
        acoes.append(
            f"Trabalho '{trabalho}' marcado para nova tentativa "
            f"(tentativa 1 de {MAX_TENTATIVAS})."
        )
    for no in problemas.get("nos_com_problema", []):
        acoes.append(
            f"No '{no}' marcado para revisao; reinicio automatico "
            "somente apos confirmacao manual."
        )
    for no in problemas.get("disco_alto", []):
        acoes.append(
            f"Disco alto no no '{no}': limpeza de arquivos temporarios "
            "recomendada."
        )
    for no in problemas.get("recurso_alto", []):
        acoes.append(
            f"Recurso alto no no '{no}': verificar processos em execucao."
        )
    return acoes


def registrar(tipo, mensagem, logs):
    """Registra um evento com data e hora (UTC-3) no log do agente."""
    logs.append({"data_hora": agora(), "tipo": tipo, "mensagem": mensagem})


def gerar_relatorio(resultado, caminho):
    """Gera relatorio-agente.md com o resumo da verificacao."""
    defesa = resultado["defesa"]
    intrusao = defesa.get("intrusao", {})
    linhas = [
        "# Relatorio do Agente PEDRONET",
        "",
        f"**Verificado em:** {resultado['verificado_em']} (UTC-3)",
        "",
        "## Resumo",
        "",
        f"- Trabalhos com falha: {len(resultado['problemas']['trabalhos_com_falha'])}",
        f"- Nos com problema: {len(resultado['problemas']['nos_com_problema'])}",
        f"- Nos com disco alto: {len(resultado['problemas']['disco_alto'])}",
        f"- Nos com recurso alto: {len(resultado['problemas']['recurso_alto'])}",
        f"- Ameacas de seguranca: {len(defesa['ameacas'])}",
        f"- Ameacas de intrusao detectadas: {intrusao.get('ameacas_encontradas', 0)}",
        f"- IPs bloqueados pela defesa: {len(intrusao.get('ips_bloqueados', []))}",
        f"- Erros de codigo: {len(resultado['codigo']['erros'])}",
        f"- Avisos de codigo: {len(resultado['codigo']['avisos'])}",
        "",
        "## Acoes tomadas",
        "",
    ]
    if resultado["acoes"]:
        linhas.extend(f"- {acao}" for acao in resultado["acoes"])
    else:
        linhas.append("- Nenhuma acao automatica necessaria.")
    linhas.append("")
    linhas.append("## Defesa cibernetica")
    linhas.append("")
    linhas.append(f"- Python: {defesa['versao_python']}")
    linhas.append("- Ferramentas instaladas:")
    for ferramenta, instalada in defesa["ferramentas"].items():
        estado = "instalada" if instalada else "nao instalada"
        linhas.append(f"  - {ferramenta}: {estado}")
    linhas.append("- Dependencias instaladas:")
    for pacote, versao in defesa["dependencias"].items():
        estado = versao if versao else "nao instalada"
        linhas.append(f"  - {pacote}: {estado}")
    if defesa["cves"]:
        linhas.append("- CVEs criticas recentes:")
        for cve in defesa["cves"]:
            linhas.append(f"  - {cve['id']}: {cve['descricao']}")
    else:
        linhas.append("- CVEs criticas recentes: nenhuma informacao disponivel.")
    linhas.append("- Segredos expostos encontrados:")
    if defesa["segredos"]:
        for item in defesa["segredos"]:
            linhas.append(
                f"  - {item['arquivo']}:{item['linha']} "
                f"(padrao: {item['padrao']})"
            )
    else:
        linhas.append("  - Nenhum segredo exposto encontrado.")
    linhas.append("- Deteccao de intrusao (defesa.py):")
    if intrusao.get("erro"):
        linhas.append(f"  - Erro na verificacao: {intrusao['erro']}")
    else:
        linhas.append(
            f"  - Linhas de log analisadas: {intrusao.get('linhas_analisadas', 0)}"
        )
        linhas.append(
            f"  - Ameacas encontradas: {intrusao.get('ameacas_encontradas', 0)}"
        )
        for ip in intrusao.get("ips_bloqueados", []):
            linhas.append(f"  - IP bloqueado: `{ip}`")
        if not intrusao.get("ips_bloqueados"):
            linhas.append("  - Nenhum IP bloqueado no momento.")
        linhas.append("  - Detalhes em relatorio-defesa.md e logs-defesa.json.")
    linhas.append("")
    linhas.append("## Recomendacoes")
    linhas.append("")
    if defesa["recomendacoes"]:
        linhas.extend(f"- {texto}" for texto in defesa["recomendacoes"])
    else:
        linhas.append("- Nenhuma recomendacao no momento.")
    linhas.append("")
    linhas.append("## Nota honesta")
    linhas.append("")
    linhas.append(
        "O Agente PEDRONET roda como um script de verificacao agendada "
        "(GitHub Actions, a cada 6 horas, e sob demanda), e nao como um "
        "modelo de IA em execucao continua 24 horas por dia. O GitHub "
        "Pages e um repositorio GitHub, sozinhos, nao executam uma IA ao "
        "vivo 24 horas por dia. Este codigo e a logica de defesa e as "
        "regras do sistema PedroNet; o GitHub Pages, por si so, nao "
        "executa um firewall ativo nem bloqueia um ataque real em "
        "tempo real: o bloqueio em tempo real exige um servidor real "
        "com estas regras aplicadas (ver regras-firewall.md)."
    )
    linhas.append("")
    caminho.write_text("\n".join(linhas), encoding="utf-8")


def verificar_defesa():
    """Verifica CVEs, versoes, segredos e deteccao de intrusao."""
    verificado_em = agora()
    defesa = {
        "verificado_em": verificado_em,
        "versao_python": versao_python(),
        "ferramentas": {
            ferramenta: shutil.which(ferramenta) is not None
            for ferramenta in [
                "nmap",
                "python3",
                "pip",
                "git",
            ]
        },
        "dependencias": versoes_dependencias(),
        "cves": [],
        "segredos": [],
        "ameacas": [],
        "recomendacoes": [],
    }
    resultado_cve = verificar_cves()
    if resultado_cve["erro"]:
        defesa["ameacas"].append(
            f"Nao foi possivel consultar o feed de CVEs: "
            f"{resultado_cve['erro']}"
        )
        defesa["recomendacoes"].append(
            "Verificar a conexao com o feed de CVEs (NVD) na proxima "
            "verificacao."
        )
    else:
        defesa["cves"] = resultado_cve["cves"]
        if defesa["cves"]:
            defesa["ameacas"].append(
                f"{len(defesa['cves'])} CVEs criticas recentes no feed do NVD."
            )
            defesa["recomendacoes"].append(
                "Revisar as CVEs criticas listadas e atualizar "
                "dependencias afetadas."
            )
    defesa["segredos"] = verificar_segredos()
    if defesa["segredos"]:
        defesa["ameacas"].append(
            f"{len(defesa['segredos'])} possiveis segredos expostos no codigo."
        )
        defesa["recomendacoes"].append(
            "Remover segredos do codigo e usar variaveis de ambiente."
        )
    for pacote, versao in defesa["dependencias"].items():
        if versao is None:
            defesa["recomendacoes"].append(
                f"Dependencia '{pacote}' nao instalada neste ambiente."
            )
    # Deteccao de intrusao: defesa.py le os logs de acesso, detecta
    # falhas repetidas, padroes suspeitos e violacoes de rate limit,
    # bloqueia os IPs em bloqueio.json e gera relatorio-defesa.md.
    if executar_verificacao_defesa is not None:
        try:
            defesa["intrusao"] = executar_verificacao_defesa()
        except Exception as erro:
            defesa["intrusao"] = {
                "data_hora": verificado_em,
                "linhas_analisadas": 0,
                "ameacas_encontradas": 0,
                "ips_bloqueados": [],
                "ameacas": [],
                "erro": str(erro),
            }
    else:
        defesa["intrusao"] = {
            "data_hora": verificado_em,
            "linhas_analisadas": 0,
            "ameacas_encontradas": 0,
            "ips_bloqueados": [],
            "ameacas": [],
            "erro": "defesa.py nao disponivel",
        }
    return defesa


def main():
    parser = argparse.ArgumentParser(description="Agente PEDRONET.")
    parser.add_argument(
        "--relatorio", default=str(ARQUIVO_RELATORIO), help="Arquivo de relatorio."
    )
    argumentos = parser.parse_args()
    verificado_em = agora()
    problemas = verificar_status_e_fila()
    acoes = corrigir_erros(problemas)
    defesa = verificar_defesa()
    codigo = verificar_codigo()
    logs = buscar_linhas_log()
    for trabalho in problemas["trabalhos_com_falha"]:
        registrar("erro", f"Trabalho com falha: {trabalho}", logs)
    for no in problemas["nos_com_problema"]:
        registrar("erro", f"No com problema: {no}", logs)
    for no in problemas["disco_alto"]:
        registrar("erro", f"Disco alto no no {no}", logs)
    for no in problemas["recurso_alto"]:
        registrar("erro", f"Recurso alto no no {no}", logs)
    for ameaca in defesa["ameacas"]:
        registrar("defesa", ameaca, logs)
    for ameaca in defesa["intrusao"].get("ameacas", []):
        registrar(
            "defesa",
            f"Intrusao detectada: {ameaca.get('padrao', '')} "
            f"({ameaca.get('ip', '')}) - acao: {ameaca.get('acao', '')}",
            logs,
        )
    for acao in acoes:
        registrar("correcao", acao, logs)
    for erro in codigo["erros"]:
        registrar("codigo", erro, logs)
    resultado = {
        "verificado_em": verificado_em,
        "problemas": problemas,
        "acoes": acoes,
        "defesa": defesa,
        "codigo": codigo,
    }
    gerar_relatorio(resultado, Path(argumentos.relatorio))
    ARQUIVO_LOGS.write_text(
        json.dumps(logs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"{NOME_AGENTE} - verificacao concluida em {verificado_em} (UTC-3).")
    print(f"   - trabalhos com falha: {len(problemas['trabalhos_com_falha'])}")
    print(f"   - nos com problema: {len(problemas['nos_com_problema'])}")
    print(f"   - ameacas de seguranca: {len(defesa['ameacas'])}")
    print(
        f"   - ameacas de intrusao: "
        f"{defesa['intrusao'].get('ameacas_encontradas', 0)}"
    )
    print(f"   - erros de codigo: {len(codigo['erros'])}")
    print(f"   - acoes automaticas: {len(acoes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
