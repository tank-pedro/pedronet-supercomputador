# Regras de Firewall — PedroNet

Documentação das regras de firewall do sistema PedroNet e dos passos
para aplicá-las em um servidor real. Estas regras valem junto com o
módulo `defesa.py` (detecção e bloqueio por IP) e com a lista de
bloqueio `bloqueio.json`.

> Atenção: o GitHub Pages, por si só, não executa um firewall ativo
> nem bloqueia um ataque real em tempo real. O bloqueio em tempo real
exige um servidor real com estas regras aplicadas.

## 1. Princípio geral

- Negar todo o tráfego de entrada por padrão.
- Liberar somente as portas necessárias, listadas abaixo.
- Todo o tráfego de saída necessário ao funcionamento do sistema
  permanece liberado; o restante é avaliado caso a caso.
- Nenhuma porta de administração fica aberta para a internet sem
  restrição de origem.

## 2. Portas liberadas

| Porta | Serviço | Origem permitida |
|------:|---------|------------------|
| 22/tcp | SSH | Somente IPs de administração conhecidos |
| 80/tcp | HTTP | Qualquer origem (redireciona para HTTPS) |
| 443/tcp | HTTPS | Qualquer origem |

Todas as demais portas de entrada são negadas.

## 3. Regras de entrada

1. Negar toda a entrada por padrão (`default deny incoming`).
2. Permitir entrada nas portas 22, 80 e 443, conforme a tabela acima.
3. Permitir tráfego de retorno de conexões já estabelecidas.
4. Negar qualquer outra tentativa de conexão de entrada e registrar
   a tentativa no log do firewall.

## 4. Limite de tentativas de login (rate limit)

- Máximo de 5 tentativas de login com falha por IP em 10 minutos.
- Acima de 60 requisições por minuto do mesmo IP, o tráfego passa
  a ser limitado e, persistindo, o IP é bloqueado.
- Após 5 falhas de acesso, o IP é incluído em `bloqueio.json` por
  24 horas (ver `defesa.py`).
- Tentativas contra contas inexistentes contam do mesmo modo que
  tentativas contra contas existentes.

## 5. Bloqueio de falhas repetidas

- O fail2ban monitora os logs de autenticação e de acesso.
- Um IP com 5 falhas em 10 minutos é bloqueado no firewall por
  1 hora na primeira ocorrência e por 24 horas nas reincidências.
- IPs da lista `bloqueio.json` são bloqueados no firewall do
  servidor enquanto o bloqueio estiver vigente.
- Bloqueios expirados são removidos; reincidência gera novo
  bloqueio com o prazo cheio.

## 6. Implantação em um servidor real (Ubuntu/Debian)

> Estes passos são para quando o PedroNet tiver um servidor real.
> Nenhum servidor foi contratado ou configurado por este documento.

### 6.1 Atualizações

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y ufw fail2ban unattended-upgrades
sudo systemctl enable --now unattended-upgrades
```

### 6.2 UFW — aplicar as regras

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from SEU_IP_DE_ADMINISTRACAO to any port 22 proto tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw limit 22/tcp
sudo ufw enable
sudo ufw status verbose
```

Substitua `SEU_IP_DE_ADMINISTRACAO` pelo IP fixo de administração.
Se não houver IP fixo, mantenha a porta 22 restrita com `ufw limit` e
com fail2ban ativo, e revise a origem permitida com frequência.

### 6.3 fail2ban — bloqueio de falhas repetidas

Criar `/etc/fail2ban/jail.local`:

```ini
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 5
banaction = ufw

[sshd]
enabled = true
port = 22
logpath = %(sshd_log)s
bantime = 24h

[nginx-http-auth]
enabled = true
port = http,https
logpath = /var/log/nginx/error.log
```

Depois:

```bash
sudo systemctl enable --now fail2ban
sudo fail2ban-client status
sudo fail2ban-client status sshd
```

### 6.4 SSH somente com chave

Em `/etc/ssh/sshd_config`:

```
PasswordAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
ChallengeResponseAuthentication no
UsePAM no
```

Depois de copiar a chave pública autorizada para o servidor:

```bash
sudo systemctl restart ssh
```

Nunca desative a autenticação por senha antes de confirmar que o
acesso por chave funciona.

### 6.5 Rotina de defesa

```bash
# Verificação de defesa do PedroNet (gera relatorio-defesa.md)
python3 defesa.py

# Revisar eventos e bloqueios
cat logs-defesa.json
cat bloqueio.json
sudo ufw status numbered
```

## 7. Verificação

- `sudo ufw status verbose` mostra as regras ativas.
- `sudo fail2ban-client status` mostra os IPs banidos.
- `python3 defesa.py` executa a verificação e atualiza
  `logs-defesa.json` e `relatorio-defesa.md`.
- Testes de acesso a portas negadas devem ser feitos somente a
  partir de um IP autorizado, em janela combinada, e registrados.

## 8. Revisão

- Revisar estas regras a cada mudança de serviço ou de porta.
- Remover portas que deixarem de ser necessárias.
- Manter o sistema e o fail2ban atualizados.
