# Ferramentas do Supercomputador PedroNet

Lista das ferramentas do sistema PedroNet, agrupadas por área. Os status e valores mostrados no painel e no módulo `ferramentas.py` são dados de exemplo.

## 1. Monitoramento

- **Monitor de CPU** — acompanha o uso de CPU de cada nó, por núcleo e por trabalho.
- **Monitor de memória** — acompanha a memória usada e livre de cada nó.
- **Monitor de temperatura** — acompanha a temperatura dos nós e dos racks e avisa quando passa do limite de exemplo.
- **Monitor de energia** — acompanha o consumo de energia por nó e por rack.
- **Monitor de rede** — acompanha o tráfego de rede entre os nós.
- **Monitor de discos** — acompanha o espaço usado e livre em cada disco.

## 2. Fila de trabalhos / jobs

- **Fila de trabalhos** — organiza os trabalhos em fila, por ordem de chegada e prioridade.
- **Gerenciador de jobs** — inicia, pausa, cancela e conclui trabalhos.
- **Controle de prioridade** — define a prioridade de cada trabalho: alta, média ou baixa.
- **Histórico de trabalhos** — registra os trabalhos concluídos e o nó usado.

## 3. Agendamento

- **Agendador de trabalhos** — agenda trabalhos para horários definidos.
- **Agendamento recorrente** — repete trabalhos em dias e horários definidos.
- **Calendário de uso** — mostra os horários reservados em cada nó.

## 4. Armazenamento / nuvem

- **Nuvem de arquivos** — organiza os arquivos de trabalho neste repositório GitHub.
- **Gerenciador de arquivos** — envia, organiza e localiza arquivos por trabalho.
- **Controle de espaço** — mostra o espaço usado e livre, como no painel `index.html`.

## 5. Backup

- **Backup de trabalhos** — copia os arquivos e dados dos trabalhos para um local seguro.
- **Restauração de backup** — restaura arquivos e dados de um backup.
- **Verificação de backup** — confere se o backup está completo.

## 6. Segurança

- **Controle de acesso** — define quem pode entrar no painel e no sistema.
- **Registro de acessos** — registra quem entrou e quando.
- **Proteção de arquivos** — protege os arquivos contra alteração e exclusão sem permissão.

## 7. Rede

- **Mapa da rede** — mostra os nós, os racks e as ligações entre eles.
- **Teste de conexão** — testa a conexão entre os nós.
- **Controle de tráfego** — acompanha o tráfego de rede por nó.

## 8. Logs

- **Visualizador de logs** — mostra os registros do sistema por data e por nó.
- **Busca em logs** — busca erros e eventos nos registros.
- **Alertas** — avisa sobre erros, nós em manutenção e filas paradas.

## 9. Usuários / permissões

- **Cadastro de usuários** — cadastra os usuários do sistema PedroNet.
- **Permissões** — define o que cada usuário pode ver, criar e alterar.
- **Perfis** — organiza os usuários por perfil, como administrador e operador.

## 10. Banco de dados

- **Banco local SQLite** — banco `supercomputador.db`, criado por `sistema.py`, com as tabelas `trabalhos` e `nos`.
- **Esquema do banco** — criação das tabelas em `schema.sql`.
- **Consulta de dados** — consulta trabalhos e nós por status, prioridade e rack.

## 11. Ferramentas de análise

- **Relatórios** — gera relatórios de trabalhos, nós e armazenamento.
- **Gráficos do painel** — mostra o uso de CPU, memória e armazenamento no painel.
- **Resumo do sistema** — resumo impresso por `sistema.py` e por `ferramentas.py`, com totais de nós, trabalhos e ferramentas.

## Arquivos relacionados

- Painel: `index.html` (seção "Ferramentas")
- Módulo das ferramentas: `ferramentas.py`
- Sistema e banco de dados: `sistema.py`, `schema.sql`, `dados-exemplo.json`
