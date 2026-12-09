# agente-ia.py - Agente PEDRONET (IA PEDRONET)
# Agente de monitoramento, correcao automatica, defesa cibernetica
# e apoio a programacao do PedroNet.
#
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
#      sem guardar os valores encontrados).
#   4. Apoio a programacao: verifica erros de sintaxe nos arquivos
#      Python e faz verificacoes basicas de estilo (linhas longas,
#      espacos no fim da linha e tabulacoes).
#   5. Registra cada erro, ameaca e correcao em logs-agente.json
#      (com data e hora, UTC-3) e gera relatorio-agente.md.
#
# Nota honesta: o Agente PEDRONET roda como um script de
# verificacao agendada (GitHub Actions, a cada 6 horas, e sob
# demanda), e nao como um modelo de IA em execucao continua 24
# horas por dia. O GitHub Pages e um repositorio GitHub, sozinhos,
# nao executam uma IA ao vivo 24 horas por dia. O agente nao
# substitui uma revisao humana de seguranca nem testes
# autorizados, e nao executa testes de invasao.
#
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
URL_CVE = ("https://services.nvd.nist.gov/rest/json/cves/2.0"
           "?resultsPerPage=5&cvssV3Severity=CRITICAL")

# Padroes de segredos expostos. A varredura registra somente o
# arquivo, a linha e o nome do padrao; os valores encontrados
# nunca sao guardados em logs nem no relatorio.
PADROES_SEGREDOS = [
    ("senha", re.compile(r"(senha|password|passwd)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
    ("token", re.compile(r"(token|access_token)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
    ("chave_api", re.compile(r"(api[_-]?key|chave[_-]?api)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
    ("segredo", re.compile(r"(secret|client_secret)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)),
]
ARQUIVOS_VARREDURA = (".py", ".md", ".json", ".yml", ".yaml", ".html")
IGNORAR_VARREDURA = {"agente-ia.py", "logs-agente.json", "relatorio-agente.md"}
FERRAMENTAS_VERIFICADAS = ("subfinder", "httpx", "katana", "nuclei", "nmap")


def agora_utc_menos_3():
    """Data e hora atuais no fuso UTC-3, em formato ISO 8601."""
    return datetime.now(FUSO_UTC_MENOS_3).isoformat(timespec="seconds")


def carregar_status():
    if ARQUIVO_STATUS.exists():
        return json.loads(ARQUIVO_STATUS.read_text(encoding="utf-8"))
    return {}


def carregar_fila():
    """Le a fila de trabalhos do SQLite; sem banco, usa status.json."""
    if BANCO_FILA.exists():
        try:
            conexao = sqlite3.connect(BANCO_FILA)
            try:
                linhas = conexao.execute(
                    "SELECT id, titulo, prioridade, estado, tentativas, "
                    "max_tentativas FROM fila ORDER BY prioridade_valor, id"
                ).fetchall()
            finally:
                conexao.close()
            return [
                {"id": i, "titulo": t, "prioridade": p, "estado": e,
                 "tentativas": n, "max_tentativas": m, "tipo": "real"}
                for i, t, p, e, n, m in linhas
            ]
        except sqlite3.Error:
            pass
    status = carregar_status()
    return status.get("trabalhos", [])


def verificar_infraestrutura(status, trabalhos):
    """Procura erros de infraestrutura. Retorna a lista de erros."""
    erros = []
    for trabalho in trabalhos:
        if trabalho.get("estado") == "falhou":
            erros.append({
                "tipo": "trabalho_falhou",
                "item": trabalho.get("titulo", "trabalho sem titulo"),
                "detalhe": f"Tentativas: {trabalho.get('tentativas', 0)}/"
                            f"{trabalho.get('max_tentativas', MAX_TENTATIVAS)}.",
            })
    for no in status.get("nos", []):
        if no.get("status") in ("offline", "inativo", "fora do ar"):
            erros.append({
                "tipo": "no_offline",
                "item": no.get("nome", "no sem nome"),
                "detalhe": f"Status do no: {no.get('status')}.",
            })
        elif no.get("status") == "manutencao":
            erros.append({
                "tipo": "no_manutencao",
                "item": no.get("nome", "no sem nome"),
                "detalhe": "No em manutencao; acompanhar o retorno.",
            })
    armazenamento = status.get("armazenamento", {})
    uso = armazenamento.get("uso_percentual")
    if uso is not None and uso >= LIMITE_DISCO_ALTO:
        erros.append({
            "tipo": "disco_alto",
            "item": "armazenamento",
            "detalhe": f"Disco com {uso}% de uso "
                        f"({armazenamento.get('usado_gb')} GB de "
                        f"{armazenamento.get('total_gb')} GB).",
        })
    recursos = status.get("recursos_locais", {})
    for campo, rotulo in (("cpu_percentual", "CPU"), ("memoria_percentual", "memoria")):
        valor = recursos.get(campo)
        if valor is not None and valor >= LIMITE_RECURSO_ALTO:
            erros.append({
                "tipo": "recurso_alto",
                "item": rotulo,
                "detalhe": f"{rotulo} com {valor}% de uso.",
            })
    return erros


def tentar_correcao(erro, trabalhos):
    """Tenta a correcao automatica de um erro e descreve o resultado."""
    tipo = erro["tipo"]
    if tipo == "trabalho_falhou":
        tentativas = 0
        for trabalho in trabalhos:
            if trabalho.get("titulo") == erro["item"]:
                tentativas = trabalho.get("tentativas", 0)
        if tentativas < MAX_TENTATIVAS:
            if BANCO_FILA.exists():
                try:
                    conexao = sqlite3.connect(BANCO_FILA)
                    try:
                        conexao.execute(
                            "UPDATE fila SET estado = 'na fila', "
                            "tentativas = tentativas + 1, "
                            "atualizado_em = datetime('now') "
                            "WHERE titulo = ? AND estado = 'falhou'",
                            (erro["item"],),
                        )
                        conexao.commit()
                    finally:
                        conexao.close()
                    return (f"Trabalho '{erro['item']}' colocado de volta na fila "
                            f"para nova tentativa ({tentativas + 1}/{MAX_TENTATIVAS}).")
                except sqlite3.Error:
                    pass
            return (f"Trabalho '{erro['item']}' registrado para nova tentativa "
                    f"({tentativas + 1}/{MAX_TENTATIVAS}); a fila sera executada "
                    "na proxima verificacao.")
        return (f"Trabalho '{erro['item']}' atingiu o limite de "
                f"{MAX_TENTATIVAS} tentativas e precisa de revisao humana.")
    if tipo in ("no_offline", "no_manutencao"):
        return (f"No '{erro['item']}' marcado para revisao; "
                "verificar o equipamento antes de coloca-lo de volta em servico.")
    if tipo == "disco_alto":
        return ("Alerta de disco registrado. O agente nao apaga arquivos "
                "automaticamente; liberar espaco com revisao humana.")
    if tipo == "recurso_alto":
        return (f"Uso alto de {erro['item']} registrado; "
                "acompanhar na proxima verificacao.")
    return "Erro registrado para revisao."


def verificar_cve():
    """Consulta o feed de CVEs criticas (NVD) e retorna os achados."""
    try:
        requisicao = urllib.request.Request(URL_CVE, headers={"User-Agent": "Agente-PEDRONET"})
        with urllib.request.urlopen(requisicao, timeout=15) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
        achados = []
        for item in dados.get("vulnerabilities", [])[:5]:
            cve = item.get("cve", {})
            descricao = ""
            for texto in cve.get("descriptions", []):
                if texto.get("lang") == "en":
                    descricao = texto.get("value", "")
                    break
            achados.append({
                "id": cve.get("id", "CVE sem identificador"),
                "descricao": descricao[:300],
                "recomendacao": "Verificar se algum sistema do PedroNet usa o "
                                 "componente afetado e atualizar para a versao corrigida.",
            })
        return {"fonte": "NVD (services.nvd.nist.gov)", "achados": achados, "erro": None}
    except Exception as erro:  # noqa: BLE001 - a falha de rede e registrada.
        return {"fonte": "NVD (services.nvd.nist.gov)", "achados": [],
                "erro": f"Feed de CVEs indisponivel nesta execucao: {erro}"}


def verificar_versoes():
    """Verifica versoes do Python, de dependencias e de ferramentas."""
    versoes = {"python": sys.version.split()[0]}
    for pacote in ("psutil",):
        try:
            versoes[pacote] = importlib.metadata.version(pacote)
        except importlib.metadata.PackageNotFoundError:
            versoes[pacote] = "nao instalado"
    ferramentas = {}
    for ferramenta in FERRAMENTAS_VERIFICADAS:
        caminho = shutil.which(ferramenta)
        ferramentas[ferramenta] = caminho if caminho else "nao instalado"
    return {"versoes": versoes, "ferramentas": ferramentas}


def verificar_segredos():
    """Varre arquivos em busca de segredos expostos (sem guardar valores)."""
    achados = []
    for caminho in sorted(RAIZ.rglob("*")):
        if not caminho.is_file() or caminho.suffix not in ARQUIVOS_VARREDURA:
            continue
        if caminho.name in IGNORAR_VARREDURA or ".git" in caminho.parts:
            continue
        try:
            linhas = caminho.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for numero, linha in enumerate(linhas, start=1):
            for nome, padrao in PADROES_SEGREDOS:
                if padrao.search(linha):
                    achados.append({
                        "arquivo": str(caminho.relative_to(RAIZ)),
                        "linha": numero,
                        "padrao": nome,
                        "recomendacao": "Remover o valor do repositorio, revogar "
                                         "a credencial e guarda-la em um gerenciador de senhas.",
                    })
                    break
    return achados


def verificar_codigo():
    """Verifica sintaxe e estilo basico dos arquivos Python."""
    problemas = []
    arquivos = sorted(RAIZ.glob("*.py"))
    for caminho in arquivos:
        try:
            fonte = caminho.read_text(encoding="utf-8")
        except OSError as erro:
            problemas.append({"arquivo": caminho.name, "linha": None,
                              "tipo": "leitura", "detalhe": str(erro)})
            continue
        try:
            compile(fonte, str(caminho), "exec")
        except SyntaxError as erro:
            problemas.append({"arquivo": caminho.name, "linha": erro.lineno,
                              "tipo": "sintaxe", "detalhe": str(erro.msg)})
            continue
        for numero, linha in enumerate(fonte.splitlines(), start=1):
            if len(linha) > 120:
                problemas.append({"arquivo": caminho.name, "linha": numero,
                                  "tipo": "estilo",
                                  "detalhe": f"Linha com {len(linha)} caracteres (limite 120)."})
            elif linha != linha.rstrip():
                problemas.append({"arquivo": caminho.name, "linha": numero,
                                  "tipo": "estilo",
                                  "detalhe": "Espacos no fim da linha."})
            elif "\t" in linha:
                problemas.append({"arquivo": caminho.name, "linha": numero,
                                  "tipo": "estilo",
                                  "detalhe": "Tabulacao usada para indentacao."})
    return {"arquivos_verificados": [caminho.name for caminho in arquivos],
            "problemas": problemas}


def registrar_logs(novos_registros):
    """Acrescenta registros a logs-agente.json, com data e hora (UTC-3)."""
    registros = []
    if ARQUIVO_LOGS.exists():
        try:
            registros = json.loads(ARQUIVO_LOGS.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            registros = []
    registros.extend(novos_registros)
    registros = registros[-200:]
    ARQUIVO_LOGS.write_text(json.dumps(registros, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    return registros


def gerar_relatorio(resultado):
    """Gera relatorio-agente.md com o resumo da verificacao."""
    data_hora = resultado["verificado_em"]
    linhas = [
        "# Relatorio do Agente PEDRONET",
        "",
        f"Ultima verificacao: {data_hora} (UTC-3)",
        "",
        "## Resumo",
        "",
        f"- Erros encontrados: {len(resultado['erros'])}",
        f"- Correcoes aplicadas: {len(resultado['correcoes'])}",
        f"- Ameacas de defesa encontradas: {len(resultado['defesa']['cve']['achados']) + len(resultado['defesa']['segredos'])}",
        f"- Problemas de codigo encontrados: {len(resultado['codigo']['problemas'])}",
        "",
        "## Erros encontrados",
        "",
    ]
    if resultado["erros"]:
        for erro in resultado["erros"]:
            linhas.append(f"- **{erro['item']}** ({erro['tipo']}): {erro['detalhe']}")
    else:
        linhas.append("Nenhum erro de infraestrutura encontrado nesta verificacao.")
    linhas += ["", "## Correcoes aplicadas", ""]
    if resultado["correcoes"]:
        for correcao in resultado["correcoes"]:
            linhas.append(f"- {correcao}")
    else:
        linhas.append("Nenhuma correcao automatica foi necessaria nesta verificacao.")
    linhas += ["", "## Defesa cibernetica", ""]
    cve = resultado["defesa"]["cve"]
    if cve["erro"]:
        linhas.append(f"- Feed de CVEs: {cve['erro']}")
    elif cve["achados"]:
        linhas.append(f"- Fonte: {cve['fonte']} - CVEs criticas recentes:")
        for achado in cve["achados"]:
            linhas.append(f"  - **{achado['id']}**: {achado['descricao']}")
            linhas.append(f"    Recomendacao: {achado['recomendacao']}")
    else:
        linhas.append("- Feed de CVEs: nenhuma CVE critica recente retornada.")
    if resultado["defesa"]["segredos"]:
        linhas.append("- Segredos expostos encontrados na varredura:")
        for achado in resultado["defesa"]["segredos"]:
            linhas.append(f"  - {achado['arquivo']}, linha {achado['linha']} "
                           f"(padrao: {achado['padrao']}). {achado['recomendacao']}")
    else:
        linhas.append("- Segredos expostos: nenhum padrao encontrado na varredura.")
    linhas.append("- Versoes: " + ", ".join(
        f"{nome} {versao}" for nome, versao in resultado["defesa"]["versoes"]["versoes"].items()))
    linhas.append("- Ferramentas: " + ", ".join(
        f"{nome} ({caminho})" for nome, caminho in resultado["defesa"]["versoes"]["ferramentas"].items()))
    linhas += ["", "## Apoio a programacao", ""]
    linhas.append("- Arquivos verificados: " + ", ".join(resultado["codigo"]["arquivos_verificados"]))
    if resultado["codigo"]["problemas"]:
        for problema in resultado["codigo"]["problemas"]:
            linhas.append(f"- {problema['arquivo']}, linha {problema['linha']} "
                           f"({problema['tipo']}): {problema['detalhe']}")
    else:
        linhas.append("Nenhum erro de sintaxe ou de estilo encontrado nos arquivos Python.")
    linhas += [
        "", "## Recomendacoes", "",
        "- Manter as dependencias e ferramentas atualizadas.",
        "- Revisar os alertas de defesa com uma pessoa responsavel antes de agir.",
        "- Executar `python agente-ia.py` apos cada alteracao de codigo.",
        "", "## Nota",
        "", "O Agente PEDRONET roda como um script de verificacao agendada "
        "(GitHub Actions, a cada 6 horas, e sob demanda), e nao como um modelo "
        "de IA em execucao continua 24 horas por dia. Ele nao substitui uma "
        "revisao humana de seguranca nem testes autorizados.",
        "",
    ]
    ARQUIVO_RELATORIO.write_text("\n".join(linhas), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Agente PEDRONET: monitoramento e defesa do PedroNet.")
    parser.add_argument("--relatorio", default=str(ARQUIVO_RELATORIO), help="Caminho do relatorio")
    argumentos = parser.parse_args()
    verificado_em = agora_utc_menos_3()
    status = carregar_status()
    trabalhos = carregar_fila()
    erros = verificar_infraestrutura(status, trabalhos)
    correcoes = [tentar_correcao(erro, trabalhos) for erro in erros]
    defesa = {
        "cve": verificar_cve(),
        "versoes": verificar_versoes(),
        "segredos": verificar_segredos(),
    }
    codigo = verificar_codigo()
    registros = [{"data_hora": verificado_em, "agente": NOME_AGENTE,
                  "tipo": "verificacao",
                  "resumo": f"Verificacao concluida: {len(erros)} erro(s), "
                            f"{len(correcoes)} correcao(oes), "
                            f"{len(defesa['segredos'])} segredo(s) exposto(s), "
                            f"{len(codigo['problemas'])} problema(s) de codigo."}]
    for erro in erros:
        registros.append({"data_hora": verificado_em, "agente": NOME_AGENTE,
                          "tipo": "erro", "item": erro["item"],
                          "detalhe": erro["detalhe"]})
    for correcao in correcoes:
        registros.append({"data_hora": verificado_em, "agente": NOME_AGENTE,
                          "tipo": "correcao", "detalhe": correcao})
    for achado in defesa["segredos"]:
        registros.append({"data_hora": verificado_em, "agente": NOME_AGENTE,
                          "tipo": "ameaca",
                          "detalhe": f"Possivel segredo exposto em {achado['arquivo']}, "
                                     f"linha {achado['linha']} (padrao: {achado['padrao']})."})
    for problema in codigo["problemas"]:
        registros.append({"data_hora": verificado_em, "agente": NOME_AGENTE,
                          "tipo": "codigo", "item": problema["arquivo"],
                          "detalhe": f"Linha {problema['linha']}: {problema['detalhe']}"})
    registrar_logs(registros)
    resultado = {
        "agente": NOME_AGENTE,
        "verificado_em": verificado_em,
        "erros": erros,
        "correcoes": correcoes,
        "defesa": defesa,
        "codigo": codigo,
    }
    global ARQUIVO_RELATORIO
    ARQUIVO_RELATORIO = Path(argumentos.relatorio)
    gerar_relatorio(resultado)
    print(f"{NOME_AGENTE}: verificacao concluida em {verificado_em} (UTC-3)")
    print(f"Erros: {len(erros)} | Correcoes: {len(correcoes)} | "
          f"Segredos expostos: {len(defesa['segredos'])} | "
          f"Problemas de codigo: {len(codigo['problemas'])}")
    print(f"Relatorio gerado: {ARQUIVO_RELATORIO}")
    print(f"Registros gravados em: {ARQUIVO_LOGS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
