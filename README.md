# Supercomputador PedroNet — Painel de Gestão de Infraestrutura

![Painel do Supercomputador PedroNet](painel.png)

*Painel do Supercomputador PedroNet em funcionamento no GitHub Pages.*

**Painel publicado:** https://tank-pedro.github.io/pedronet-supercomputador/

**Repositório:** https://github.com/tank-pedro/pedronet-supercomputador

O Supercomputador PedroNet é o painel de gestão de infraestrutura da PedroNet, em desenvolvimento, para organizar trabalhos em um painel único: nós e racks, filas de trabalhos com prioridade, armazenamento de arquivos, monitoramento de recursos e ferramentas de acompanhamento.

O código deste sistema é real e roda localmente e no GitHub; a máquina física da foto é uma referência e não está conectada como servidor.

## Dados reais x dados de exemplo

O painel separa claramente os dois tipos de dados, com selos em cada item:

| Selo | Significado |
| --- | --- |
| `REAL` | Dado medido pelo agente (`agente.py`) no equipamento local ou trabalho real do PedroNet. |
| `EXEMPLO` | Dado inventado apenas para demonstrar o painel e o sistema. |

- **Real:** o trabalho [pedronet-recon](https://github.com/tank-pedro/pedronet-recon), ferramenta PedroNet que organiza subfinder, https, katana e nuclei, e os recursos locais medidos em `status.json` (CPU, memória e disco).
- **Exemplo:** os demais nós, trabalhos e valores de demonstração, marcados com o selo `EXEMPLO` no painel e com `"tipo": "exemplo"` em `status.json`.
- **Nenhum dado de cliente é armazenado neste repositório.** Veja [seguranca.md](seguranca.md).

## O que o painel mostra

- **Nós e racks:** o painel (`index.html`) mostra os nós, com CPU, memória e status.
- **Trabalhos e filas:** trabalhos organizados em fila, com prioridade e status (`na fila`, `em execução`, `concluído`, `falhou`, `cancelado`). A fila é gerenciada por `fila.py`, em SQLite.
- **Status em tempo real:** `index.html` lê `status.json` com JavaScript (`fetch`) e mostra a última atualização (UTC-3), os recursos locais e o armazenamento.
- **Armazenamento:** os arquivos de trabalho ficam organizados neste repositório GitHub, que funciona como a nuvem de arquivos da PedroNet.

## Arquivos

- `index.html` — painel do Supercomputador PedroNet, com leitura de `status.json`.
- `painel.png` — captura do painel em funcionamento no GitHub Pages.
- `status.json` — status gerado pelo agente, com nós, trabalhos, armazenamento e última atualização (UTC-3). Cada item tem `"tipo": "real"` ou `"tipo": "exemplo"`.
- `agente.py` — agente que coleta CPU, memória e disco localmente (psutil, ou fallback marcado) e grava `status.json`.
- `sistema.py` — sistema em Python com banco SQLite local. Os exemplos só são inseridos quando as tabelas estão vazias, com verificação de existência e `INSERT OR IGNORE`; executar várias vezes não duplica registros.
- `fila.py` — fila de trabalhos em SQLite, com estados, prioridades, tentativas e cancelamento.
- `seguranca.md` — requisitos de autenticação, permissões, registros e backup antes de qualquer dado de cliente ser armazenado.
- `dados-exemplo.json` — trabalhos e nós de exemplo.
- `schema.sql` — criação das tabelas `trabalhos` e `nos`.
- `ferramentas.md` — lista das ferramentas do sistema, por área.
- `ferramentas.py` — módulo Python que lista as ferramentas e imprime o status de exemplo.
- `rede.md` / `rede.py` — documentação e módulo de rede do sistema.

## Como usar o sistema

```bash
python sistema.py
python agente.py
python fila.py listar
python fila.py adicionar "Titulo do trabalho" --prioridade alta
python fila.py executar
```

- `python sistema.py` cria ou atualiza o banco local `supercomputador.db`, com as tabelas `trabalhos` e `nos`.
- `python agente.py` coleta o status local e grava `status.json`. Para atualizar o painel publicado, publique o `status.json` gerado.
- `python fila.py` gerencia a fila de trabalhos em `fila.db`.

## Segurança

Antes de armazenar qualquer dado de cliente, é preciso cumprir todos os requisitos de [seguranca.md](seguranca.md): autenticação com dois fatores, permissões mínimas, registros de acesso e backup automático, cifrado e com restauração testada. O GitHub não deve ser usado para arquivos privados de clientes.
