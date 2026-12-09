"""Rede Pedronet5G do sistema PedroNet.

Pedronet5G é o nome da rede interna (SSID) do sistema de
supercomputador PedroNet, para uso interno apenas.

Não é uma rede 5G de telecomunicação real e não é uma rede
Wi-Fi pública real: é uma configuração de rede no código
do sistema. Este módulo só registra os dados da rede e
imprime um resumo. Ele não acessa a rede e não faz varredura.
"""

NOME_DA_REDE = "Pedronet5G"
SSID = "Pedronet5G"
STATUS = "ativa"
USO = "interno"
CLIENTES_CONECTADOS = []
NOS = ["no-01", "no-02", "no-03", "no-04"]


def listar_nos():
    """Devolve a lista de nós conectados à rede interna."""
    return list(NOS)


def resumo():
    """Devolve um resumo em texto da rede Pedronet5G."""
    linhas = [
        "Rede Pedronet5G",
        f"SSID: {SSID}",
        f"Status: {STATUS}",
        f"Uso: {USO}",
        f"Nós: {', '.join(NOS)}",
        f"Clientes conectados: {len(CLIENTES_CONECTADOS)}",
    ]
    return "\n".join(linhas)


if __name__ == "__main__":
    print(resumo())
    print("Nenhum cliente conectado ainda.")
