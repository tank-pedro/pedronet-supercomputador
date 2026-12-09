# Supercomputador PedroNet

Sistema PedroNet de supercomputador: painel, organização de trabalhos e nuvem de arquivos em repositório GitHub.

O código deste sistema é real e roda localmente e no GitHub; a máquina física da foto é uma referência e não está conectada como servidor.

## O que é

O Supercomputador PedroNet é o sistema da PedroNet para organizar trabalhos em um painel único: nós e racks, filas de trabalhos, armazenamento de arquivos no repositório e ferramentas de acompanhamento. Todos os dados de trabalhos e de nós neste repositório são dados de exemplo, inventados apenas para demonstrar o painel e o sistema.

## Nós e racks

O painel (`index.html`) mostra 4 nós de exemplo:

| Nó | Rack | CPU | Memória | Status |
| --- | --- | --- | --- | --- |
| no-01 | Rack A | 32 núcleos | 128 GB | ativo |
| no-02 | Rack A | 32 núcleos | 128 GB | ativo |
| no-03 | Rack B | 64 núcleos | 256 GB | ativo |
| no-04 | Rack B | 64 núcleos | 256 GB | manutenção |

## Trabalhos e filas

Os trabalhos ficam organizados em filas, com prioridade e status (`em fila`, `em execução`, `concluído`). Os trabalhos de exemplo estão em `dados-exemplo.json` e são criados no banco de dados local pelo `sistema.py`.

## Armazenamento: nuvem de arquivos no repositório

Os arquivos de trabalho ficam organizados neste repositório GitHub, que funciona como a nuvem de arquivos da PedroNet. Cada trabalho pode ter seus arquivos na pasta do trabalho, com nome, data e responsável registrados na tabela `trabalhos`.

### Como adicionar um arquivo de trabalho

1. Crie uma pasta com o nome do trabalho, por exemplo `trabalhos/relatorio-exemplo/`.
2. Envie o arquivo para essa pasta neste repositório.
3. Registre o trabalho em `dados-exemplo.json` e rode `python sistema.py` para atualizar o banco local.

## Ferramentas

O sistema inclui ferramentas de monitoramento, fila de trabalhos, agendamento, armazenamento, backup, segurança, rede, logs, usuários e permissões, banco de dados e análise. Veja a lista completa em [`ferramentas.md`](ferramentas.md) e o módulo em [`ferramentas.py`](ferramentas.py). O painel também tem uma seção "Ferramentas" em [`index.html`](index.html).

## Como usar o sistema

```bash
python sistema.py
```

O script cria ou atualiza o banco local `supercomputador.db`, com as tabelas `trabalhos` e `nos`, insere apenas linhas de exemplo e imprime um resumo. Ele não acessa a rede, não faz varredura e não envia arquivos para nenhum servidor.

O esquema das tabelas está em [`schema.sql`](schema.sql).

## Arquivos

- `README.md` — este documento.
- `index.html` — painel do Supercomputador PedroNet.
- `sistema.py` — sistema em Python com banco SQLite local.
- `dados-exemplo.json` — trabalhos e nós de exemplo.
- `schema.sql` — criação das tabelas `trabalhos` e `nos`.
- `ferramentas.md` — lista das ferramentas do sistema, por área.
- `ferramentas.py` — módulo Python que lista as ferramentas e imprime o status de exemplo.

## Segurança

Neste repositório há apenas dados de exemplo. Não há clientes reais, senhas, documentos pessoais, oferta de trabalho pago nem testes não autorizados.
