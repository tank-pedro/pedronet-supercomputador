# Supercomputador PedroNet — Painel de Gestão de Infraestrutura

![Painel do Supercomputador PedroNet](painel.png)

*Painel do Supercomputador PedroNet em funcionamento no GitHub Pages.*

**Painel publicado:** https://tank-pedro.github.io/pedronet-supercomputador/

**Repositório:** https://github.com/tank-pedro/pedronet-supercomputador

O Supercomputador PedroNet é o painel de gestão de infraestrutura da PedroNet, em desenvolvimento, para organizar trabalhos em um painel único: nós e racks, filas de trabalhos com prioridade, armazenamento de arquivos, monitoramento de recursos e ferramentas de acompanhamento.

O código deste sistema é real e roda localmente e no GitHub; a máquina física da foto é uma referência e não está conectada como servidor.

## Agente PEDRONET — IA PEDRONET

O **Agente PEDRONET** (IA PEDRONET) é o agente de monitoramento do PedroNet. A cada verificação, ele lê `status.json` e a fila de trabalhos, procura erros e tenta corrigir os erros comuns sozinho:

- **Monitoramento:** trabalhos com falha, nós fora do ar ou em manutenção, disco e armazenamento alto, CPU ou memória alta.
- **Correção automática:** tenta novamente um trabalho com falha (até 3 tentativas), reinicia um trabalho parado e marca um nó com problema para revisão.
- **Registro:** cada erro, cada ameaça e cada correção é registrado em `logs-agente.json`, com data e hora (UTC-3), e o resumo da verificação é gerado em `relatorio-agente.md`. O painel mostra o status do agente, a última verificação, os erros encontrados e as correções aplicadas.
- **Execução agendada:** o agente roda a cada 6 horas no GitHub Actions (`.github/workflows/agente.yml`) e sob demanda, na aba Actions. Para rodar localmente: `python agente-ia.py`.

**Nota honesta:** o Agente PEDRONET roda como um script de verificação agendada, e não como um modelo de IA em execução contínua 24 horas por dia. O GitHub Pages e um repositório GitHub, sozinhos, não executam uma IA ao vivo 24 horas por dia. O agente não usa nenhum modelo com nome próprio e não substitui uma revisão humana de segurança nem testes autorizados.

### Defesa cibernética

- **Feed de CVEs:** o agente consulta o feed de CVEs críticas do NVD (National Vulnerability Database) e lista as CVEs recentes, com recomendações de atualização dos componentes afetados. Se o feed estiver indisponível, o fato é registrado nos logs.
- **Versões:** verifica a versão do Python, de dependências (psutil) e a presença das ferramentas subfinder, httpx, katana, nuclei e nmap, para identificar ferramentas ausentes ou desatualizadas.
- **Segredos expostos:** varre os arquivos do repositório em busca de padrões de senhas, tokens e chaves de API expostos no código. A varredura registra somente o arquivo, a linha e o nome do padrão; os valores encontrados nunca são guardados em logs nem no relatório.
- **Recomendações:** cada achado de defesa vem com uma recomendação, como atualizar o componente afetado, revogar a credencial exposta e guardá-la em um gerenciador de senhas.
- O agente não executa testes de invasão e não substitui uma revisão humana de segurança nem testes autorizados.

### Apoio a programação

- **Sintaxe:** verifica todos os arquivos Python do repositório e aponta arquivos com erro de sintaxe, com o nome do arquivo e a linha.
- **Estilo básico:** aponta linhas com mais de 120 caracteres, espaços no fim da linha e tabulações usadas para indentação.
- Os problemas encontrados aparecem em `relatorio-agente.md` e na seção Agente PEDRONET do painel.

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

- **Agente PEDRONET:** status do agente, última verificação, erros encontrados, correções aplicadas, ameaças de defesa e recomendações, lidos de `logs-agente.json`.
- **Nós e racks:** o painel (`index.html`) mostra os nós, com CPU, memória e status.
- **Trabalhos e filas:** trabalhos organizados em fila, com prioridade e status (`na fila`, `em execução`, `concluído`, `falhou`, `cancelado`). A fila é gerenciada por `fila.py`, em SQLite.
- **Status em tempo real:** `index.html` lê `status.json` com JavaScript (`fetch`) e mostra a última atualização (UTC-3), os recursos locais e o armazenamento.
- **Armazenamento:** os arquivos de trabalho ficam organizados neste repositório GitHub, que funciona como a nuvem de arquivos da PedroNet.

## Arquivos

- `index.html` — painel do Supercomputador PedroNet, com leitura de `status.json` e de `logs-agente.json`.
- `painel.png` — captura do painel em funcionamento no GitHub Pages.
- `status.json` — status gerado pelo agente, com nós, trabalhos, armazenamento e última atualização (UTC-3). Cada item tem `"tipo": "real"` ou `"tipo": "exemplo"`.
- `agente.py` — agente que coleta CPU, memória e disco localmente (psutil, ou fallback marcado) e grava `status.json`.
- `agente-ia.py` — Agente PEDRONET: monitoramento, correção automática, defesa cibernética e apoio a programação; grava `logs-agente.json` e `relatorio-agente.md`.
- `logs-agente.json` — registro de cada erro, ameaça e correção do Agente PEDRONET, com data e hora (UTC-3).
- `relatorio-agente.md` — relatório do Agente PEDRONET: erros, correções, defesa e código.
- `.github/workflows/agente.yml` — fluxo do GitHub Actions que executa o Agente PEDRONET a cada 6 horas e sob demanda.
- `sistema.py` — sistema em Python com banco SQLite local. Os exemplos só são inseridos quando as tabelas estão vazias, com verificação de existência e `INSERT OR IGNORE`; executar várias vezes não duplica registros.
- `sistema-anonymous.md` — Sistema atual de anonimato: Tails OS, Whonix e Qubes OS, e o Anonymous-OS de 2012, descontinuado e não confiável. Veja [sistema-anonymous.md](sistema-anonymous.md).
- 
- 
 - `fila.py` — fila de trabalhos em SQLite, com estados, prioridades, tentativas e cancelamento.
- `seguranca.md` — requisitos de autenticação, permissões, registros e backup antes de qualquer dado de cliente ser armazenado.
- `dados-exemplo.json` — dados de exemplo para desenvolvimento, sem dados reais de clientes.
- `schema.sql` — criação das tabelas `trabalhos` e `nos`.
- `ferramentas.md` — lista das ferramentas do sistema, por área.
- `ferramentas.py` — módulo Python que lista as ferramentas e imprime o status de exemplo.
- `rede.md` / `rede.py` — documentação e módulo de rede do sistema.

## Como usar o sistema

```bash
python sistema.py
python agente.py
python agente-ia.py
python fila.py listar
python fila.py adicionar "Titulo do trabalho" --prioridade alta
python fila.py executar
```

- `python sistema.py` cria ou atualiza o banco local `supercomputador.db`, com as tabelas `trabalhos` e `nos`.
- `python agente.py` coleta o status local e grava `status.json`. Para atualizar o painel publicado, publique o `status.json` gerado.
- `python agente-ia.py` executa a verificação do Agente PEDRONET e grava `logs-agente.json` e `relatorio-agente.md`.
- `python fila.py` gerencia a fila de trabalhos em `fila.db`.

## Segurança
Antes de armazenar qualquer dado de cliente, é preciso cumprir todos os requisitos de [seguranca.md](seguranca.md): autenticação com dois fatores, permissões mínimas, registros de acesso e backup automático, cifrado e com restauração testada. O GitHub não deve ser usado para arquivos privados de clientes.


## Defesa cibernética

- **Detecção de intrusão (`defesa.py`):** lê os logs de acesso, detecta tentativas repetidas de acesso com falha (5 falhas em 10 minutos), padrões suspeitos (injeção de SQL, XSS, travessia de diretório e varredura), violações de rate limit (mais de 60 requisições por minuto do mesmo IP) e IPs já presentes na lista de bloqueio.
- **Bloqueio (`bloqueio.json`):** lista de bloqueio de IPs, inicialmente vazia, com IP, motivo, data e expiração (24 horas por padrão). IPs confirmados como ameaça são incluídos nela pelo `defesa.py`.
- **Registro (`logs-defesa.json`):** cada evento de defesa é registrado com data e hora, IP, padrão detectado e ação tomada.
- **Relatório (`relatorio-defesa.md`):** gerado por `defesa.py` a cada verificação, com resumo, ameaças por padrão e IPs bloqueados.
- **Regras de firewall (`regras-firewall.md`):** liberar somente as portas necessárias (22/SSH restrito, 80 e 443), negar toda a demais entrada, limitar tentativas de login e bloquear falhas repetidas, com passos de implantação em servidor real (UFW, fail2ban, atualizações e SSH somente com chave).
  **Agente integrado:** o `agente-ia.py` chama `defesa.py` em sua verificação de defesa, e o painel (`index.html`) mostra a seção "Defesa Cibernética" com a última verificação de defesa, os IPs bloqueados, as ameaças encontradas e o link para `relatorio-defesa.md`.

Para executar a verificação de defesa:

```bash
python defesa.py
```

**Nota honesta:** este código é a lógica de defesa e as regras do sistema PedroNet; o GitHub Pages, por si só, não executa um firewall ativo nem bloqueia um ataque real em tempo real — o bloqueio em tempo real exige um servidor real com estas regras aplicadas.

## Sistema atual de anonimato - Tails OS

Não existe um único sistema oficial atual do Anonymous. O que ativistas e pessoas ligadas ao Anonymous usam hoje para anonimato é o **Tails OS**: mantido, atualizado, baseado em Tor e amnésico, com Tor Browser, Tor e armazenamento persistente cifrado. Veja [sistema-anonymous.md](sistema-anonymous.md).

Para usuários avançados, há também o **Whonix** e o **Qubes OS**. Para estudo autorizado de segurança, há o **Kali Linux** e o **Parrot OS**, sempre a partir das fontes oficiais.

**Aviso:** não baixe nem instale nenhuma imagem de sistema operacional. O Anonymous-OS de 2012, baseado no Ubuntu 11.10, foi descontinuado, não era oficial e foi suspenso pelo SourceForge após alertas de que poderia estar envolvido com trojans.
