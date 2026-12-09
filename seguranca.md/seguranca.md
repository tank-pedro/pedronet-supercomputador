# Segurança — PedroNet

Este documento define os requisitos de segurança do painel de
gestão de infraestrutura PedroNet. Nenhum dado de cliente pode ser
armazenado antes que todos os requisitos abaixo estejam cumpridos.

> **Nenhum dado de cliente é armazenado neste repositório.**
> O GitHub não deve ser usado para arquivos privados de clientes,
> senhas, documentos pessoais ou qualquer dado sensível.

## 1. Autenticação

- O acesso ao painel e aos scripts de gestão é restrito ao
  responsável pelo PedroNet, com conta própria e senha forte.
- Senhas nunca são guardadas em arquivos do repositório, em
  `status.json`, em `dados-exemplo.json` ou em capturas de tela.
- Credenciais de acesso a equipamentos e serviços ficam fora do
  repositório, em um gerenciador de senhas, e nunca em texto claro.
- O acesso por SSH usa chave individual, com senha na chave, e as
  chaves antigas ou perdidas são revogadas imediatamente.
- A autenticação de dois fatores deve estar ativa na conta do
  GitHub e em todos os serviços de gestão usados pelo PedroNet.
- Sessões e tokens de acesso têm validade limitada e são revogados
  quando não são mais necessários.

## 2. Permissões

- Cada pessoa tem apenas as permissões necessárias para a sua
  função (princípio do menor privilégio).
- Somente o responsável pode aprovar alterações na fila de
  trabalhos, em configurações de rede e em backups.
- O repositório é público e contém apenas código, documentação e
  dados de exemplo; nenhum acesso a dados de clientes passa por ele.
- Arquivos gerados localmente (`supercomputador.db`, `fila.db` e
  `status.json` com dados do equipamento) não são enviados ao
  GitHub quando contêm informações do ambiente de produção.
- Antes de publicar qualquer arquivo, é preciso confirmar que ele
  não contém nomes de clientes, endereços, telefones, documentos,
  senhas, chaves ou tokens.

## 3. Registros (logs)

- Todas as ações relevantes são registradas: início e fim de
  trabalhos, cancelamentos, falhas, acessos ao painel e alterações
  de configuração.
- Os registros contêm data e hora (UTC-3), responsável, ação e
  resultado, e nunca contêm senhas ou dados pessoais.
- Os registros são guardados localmente, com retenção mínima de
  90 dias, e revisados quando há falha, acesso incomum ou
  cancelamento fora do padrão.
- Tentativas de acesso sem autorização são registradas e tratadas
  como incidente de segurança.

## 4. Backup

- Antes de qualquer armazenamento de dados de clientes, deve
  existir um backup automático, testado e com cópia fora do
  equipamento principal.
- O backup é cifrado e o acesso à cópia é restrito ao responsável.
- A restauração é testada periodicamente; um backup que nunca foi
  restaurado não é considerado válido.
- A rotina de backup, a frequência e o responsável ficam
  documentados antes do primeiro uso com dados de clientes.

## 5. Antes de armazenar qualquer dado de cliente

Checklist obrigatório, sem exceção:

- [ ] Autenticação com dois fatores ativa e senhas fortes.
- [ ] Permissões revisadas e limitadas ao necessário.
- [ ] Registros de acesso e de trabalhos ativos.
- [ ] Backup automático, cifrado e com restauração testada.
- [ ] Local de armazenamento definido fora do GitHub, com acesso
      restrito e proteção adequada.
- [ ] Confirmação de que nenhum dado de cliente está neste
      repositório público.

## 6. O que nunca vai para o GitHub

- Dados de clientes, arquivos privados e documentos pessoais.
- Senhas, chaves de API, tokens e certificados.
- Bancos de dados de produção (`supercomputador.db`, `fila.db`).
- Capturas de tela ou registros com dados de clientes.

Em caso de vazamento acidental, o responsável deve revogar as
credenciais afetadas, remover o conteúdo do repositório e
registrar o incidente com data, hora e medidas adotadas.
