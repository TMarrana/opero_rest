# Deploy do Opero Rest

> Runbook da decisão de 2026-12-16 (`plan.md`, secção 12): **uma VPS na UE com Caddy, gunicorn e PostgreSQL 16 na mesma máquina**, um subdomínio por empresa, `opero.com.pt` com o DNS no Cloudflare.
> **O primeiro deploy fez-se a 2026-12-16 e 2026-12-17 seguindo estes passos**, e este ficheiro foi corrigido com o que não bateu certo. O que continua por experimentar está marcado com **[verificar]**. Corrigir este ficheiro na hora, quando um passo não bater certo.
> Todos os comandos correm com o utilizador `deploy` (que tem `sudo`), e não com o `root`: o login do `root` por SSH fica desligado na secção 2.

## 0. O que fica de pé

```
Internet ──► Caddy (80/443, certificado wildcard)
                └─► gunicorn (127.0.0.1:8000, 3 workers)
                        └─► PostgreSQL 16 (localhost)
                └─► (só teste.opero.com.pt) gunicorn de demonstração (127.0.0.1:8001)
                        └─► PostgreSQL 16, base opero_demo (dados inventados, ver 8.1)
Cloudflare: só o DNS (nuvem cinzenta, sem proxy)
Todos os dias 04:30 UTC: pg_dump cifrado ──► Scaleway Object Storage (só a base opero)
```

A demonstração (`teste.opero.com.pt`) vive numa **base e num serviço à parte**, para que contas com palavra-passe conhecida nunca estejam ao lado de dados de clientes. **Não entra nos backups**: refaz-se do zero com o `repor_demo`.

- **Sem fila de tarefas, sem Redis, sem volume de ficheiros enviados.** O código não guarda uploads (não há `FileField` nem `ImageField`). A cache partilhada é a tabela `opero_cache` na própria base, criada pelo `migrate`.
- **Os estáticos** são servidos pelo whitenoise, dentro do gunicorn. O Caddy só faz o HTTPS e o proxy.
- **Dois nomes de domínio** chegam ao mesmo gunicorn: `opero.com.pt` (só a página do endereço e o `/admin/`) e `<endereço>.opero.com.pt` (cada grupo).
- **Utilizadores do sistema:** `deploy` (administra, tem `sudo`, entra por SSH com chave) e `opero` (corre a aplicação e os backups, sem login).
- **Segredos** (nunca no git, nunca no chat): o `.env`, o token do Cloudflare, a chave do Scaleway e a chave privada dos backups. Os três primeiros ficam só na VPS e no cofre de palavras-passe; a chave privada dos backups fica **só no cofre**.

## 1. Antes de começar (o que tem de existir)

- [ ] `opero.com.pt` delegado ao Cloudflare e a zona **Active** no Cloudflare (`Resolve-DnsName opero.com.pt -Type NS` devolve os nameservers do Cloudflare).
- [ ] Conta na Hetzner (já existe) e uma chave SSH **só para o Opero** (`ssh-keygen -t ed25519 -f ~/.ssh/opero_restaurantes`). A VPS é **nova e só do Opero** (não partilha máquina com outro projeto). Guardar a chave privada e a palavra-passe da chave no cofre.
- [ ] Um **token da API do Cloudflare**, só nesta zona, com as permissões **Zone → DNS → Edit** e **Zone → Zone → Read**. Sem o `Zone Read` o Caddy não encontra a zona e o certificado falha. Serve ao Caddy para provar o domínio ao pedir o certificado wildcard. Não é a chave global. No painel: *My Profile → API Tokens → Create Token → modelo «Edit zone DNS»* → lápis na política → *Specific zone* `opero.com.pt` → acrescentar a permissão *Zone → Zone → Read* (fica no grupo «DNS & Zones»). Guardar o token no cofre.
- [ ] Conta no **Scaleway** (Object Storage, região Paris `fr-par`) para os backups, fora da conta Hetzner (secção 7), e aceitar o acordo de tratamento de dados (DPA) dele, porque os backups têm dados pessoais de trabalhadores.
- [ ] O PR com este ficheiro fundido na `main`, e o CI (SQLite, PostgreSQL e CSS) verde.

## 2. A máquina

1. Criar a VPS na região da UE com **Ubuntu 24.04 LTS**, 2 vCPU e 4 GB de RAM chegam para um piloto com duas casas. Na Hetzner é o tipo **CPX22** (Regular Performance, AMD: 2 vCPU, 4 GB, 80 GB; cerca de 19,5 a 20 € por mês sem IVA, a confirmar no painel), porque a linha Cost-Optimized (CX e CAX) estava esgotada a 2026-12-16. Foi criada em Helsínquia; se estiver esgotado, escolher outro local UE. Para poupar, dá para começar num plano menor e subir depois, escolhendo «só CPU e RAM» ao redimensionar (assim a mudança é reversível). O gunicorn com 3 workers ocupa cerca de 130 MB, por isso a RAM não aperta. Ativar o IPv4 e o IPv6, **os backups automáticos do fornecedor** (snapshots) e a chave SSH do Opero. Sem palavra-passe de root.
2. **Firewall nos dois sítios:** na Hetzner (Firewalls) e no `ufw`: só **22**, **80** e **443**.
3. Primeiro acesso como `root` (só desta vez) e endurecimento básico. O utilizador `deploy` leva a mesma chave SSH e uma palavra-passe (só para o `sudo`; guardá-la no cofre):

```bash
adduser deploy && usermod -aG sudo deploy
mkdir -p /home/deploy/.ssh && cp /root/.ssh/authorized_keys /home/deploy/.ssh/ && chown -R deploy:deploy /home/deploy/.ssh && chmod 700 /home/deploy/.ssh
```

4. **Antes de fechar a sessão do `root`**, abrir outra sessão como `deploy` e confirmar que entra e que o `sudo` funciona. Só depois desligar o login do `root`:

```bash
sudo tee /etc/ssh/sshd_config.d/01-opero.conf >/dev/null <<'EOF'
PermitRootLogin no
PasswordAuthentication no
EOF
sudo systemctl restart ssh
```

Confirmar que `ssh root@<ip>` é recusado e que o `deploy` continua a entrar. (O ficheiro `01-` é lido antes dos do fornecedor, e o primeiro valor é o que vale.)

5. Atualizações, `ufw` e `fail2ban`:

```bash
sudo apt update && sudo apt -y upgrade
sudo apt -y install unattended-upgrades ufw fail2ban
sudo ufw allow 22 && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw enable
sudo systemctl enable --now fail2ban
sudo fail2ban-client status sshd        # a «jail» sshd tem de estar ativa
ls /var/run/reboot-required             # se existir, reiniciar fora do serviço
```

6. A máquina fica em UTC (o Django usa `Europe/Lisbon`; não importa).
7. **No teu computador**, para entrar com um nome curto, em `~/.ssh/config`:

```
Host opero-vps
    HostName <IPv4 da VPS>
    User deploy
    IdentityFile ~/.ssh/opero_restaurantes
    IdentitiesOnly yes
```

Depois `ssh opero-vps`.

> **Dica ao colar comandos:** copiar só o que está dentro de cada bloco de código, sem os rótulos nem os parênteses à volta. Se uma listagem ficar presa em `(END)`, carregar em `q`, e correr `export PAGER=cat SYSTEMD_PAGER=` na sessão.

## 3. DNS no Cloudflare

Com a zona ativa, criar (todos **DNS only**, nuvem cinzenta):

| Tipo | Nome | Conteúdo |
|---|---|---|
| A | `@` | IPv4 da VPS |
| A | `*` | IPv4 da VPS |
| AAAA | `@` e `*` | endereço IPv6 da VPS (o `::1` da rede /64 que a Hetzner atribui) |

Porquê sem proxy: o Caddy trata do certificado e do HTTPS diretamente, e o proxy do Cloudflare introduz uma segunda camada de TLS e de cache que ainda não é preciso testar. **[verificar]** se mais tarde se quiser o proxy, o modo SSL tem de ser «Full (strict)».

## 4. PostgreSQL 16

```bash
sudo apt -y install postgresql postgresql-contrib   # o Ubuntu 24.04 traz a versão 16
sudo -u postgres psql
```

No `psql` (a palavra-passe, só letras e números, vem do cofre):

```sql
CREATE ROLE opero LOGIN PASSWORD 'TROCAR-POR-UMA-PALAVRA-PASSE-LONGA';
CREATE DATABASE opero OWNER opero ENCODING 'UTF8';
\q
```

- O PostgreSQL só escuta em `localhost` (é o padrão). Confirmar com `sudo ss -ltnp | grep 5432`: só `127.0.0.1:5432` e `[::1]:5432`. Não abrir a porta 5432 no firewall.
- `DATABASE_URL=postgres://opero:<palavra-passe>@localhost:5432/opero`
- A palavra-passe com caracteres especiais tem de ir codificada no URL (`%40` para `@`, e assim por diante). Mais simples: gerar uma só com letras e números.

## 5. A aplicação

### 5.1 Código e ambiente

Correr a partir de `/srv/opero` (o `sudo -u opero` falha se a pasta atual for a do `deploy`).

```bash
sudo apt -y install python3.12 python3.12-venv python3-dev build-essential libpq-dev git curl
sudo adduser --disabled-password --gecos "" opero
sudo mkdir -p /srv/opero && sudo chown opero:opero /srv/opero
cd /srv/opero
sudo -u opero git clone https://github.com/TMarrana/opero_rest.git /srv/opero/app
sudo -u opero python3.12 -m venv /srv/opero/venv
sudo -u opero /srv/opero/venv/bin/pip install -r /srv/opero/app/requirements.txt
```

(`requirements.txt`, não o `requirements-dev.txt`: sem pytest nem ruff em produção. Sem o `python3.12-venv` o `venv` falha com «ensurepip is not available».) O repositório está público no GitHub, por isso o `git clone` não pede credenciais. **Se passar a privado, a VPS precisa de uma deploy key só de leitura.**

### 5.2 O ficheiro `.env`

Em `/srv/opero/app/.env`, `chmod 600`, dono `opero`. Nunca entra no git.

```bash
sudo -u opero nano /srv/opero/app/.env
sudo chmod 600 /srv/opero/app/.env
```

```ini
DJANGO_SETTINGS_MODULE=config.settings.prod
DJANGO_SECRET_KEY=<gerar, ver abaixo>
DATABASE_URL=postgres://opero:<palavra-passe>@localhost:5432/opero
DJANGO_ALLOWED_HOSTS=.opero.com.pt
DJANGO_CSRF_TRUSTED_ORIGINS=https://*.opero.com.pt
OPERO_BASE_DOMAIN=opero.com.pt
SENTRY_DSN=<opcional, o DSN do projeto no Sentry>
```

Gerar a chave (só letras, números, `-` e `_`: o gerador do Django devolve símbolos como `$`, `&` e `#`, que partem o `. ./.env` da secção 5.4):

```bash
/srv/opero/venv/bin/python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Notas:
- `prod.py` não arranca sem `DJANGO_SECRET_KEY` e sem `DJANGO_ALLOWED_HOSTS`. É de propósito.
- `SECURE_SSL_REDIRECT` está ligado e o `prod.py` confia no `X-Forwarded-Proto`. O Caddy envia-o por defeito. **Se o gunicorn for acedido por HTTP direto, entra em ciclo de redirecionamentos.** Escuta só em `127.0.0.1`.
- O HSTS inclui os subdomínios (30 dias). Nenhum subdomínio de `opero.com.pt` pode ficar sem HTTPS.
- Subdomínios reservados que um grupo não pode usar (`core/validators.py`): `app`, `www`, `admin`, `api`, `static`, `media`, `mail`, `email`, `ftp`, `suporte`.

### 5.3 O CSS

O `static/css/app.css` **não está no git**: constrói-se em cada deploy. O binário é o mesmo do CI (v3.4.17, Linux x64):

```bash
cd /srv/opero
sudo -u opero mkdir -p /srv/opero/app/tools
sudo -u opero curl -fsSL -o /srv/opero/app/tools/tailwindcss \
  https://github.com/tailwindlabs/tailwindcss/releases/download/v3.4.17/tailwindcss-linux-x64
sudo -u opero chmod +x /srv/opero/app/tools/tailwindcss
```

(O `tools/tailwindcss.exe` do Windows não serve. O comando `css` escolhe `tools/tailwindcss` em Linux. O ficheiro tem cerca de 41 MB.)

### 5.4 Primeira passagem

```bash
cd /srv/opero/app
sudo -u opero bash -c 'set -a; . ./.env; set +a
  /srv/opero/venv/bin/python manage.py migrate
  /srv/opero/venv/bin/python manage.py css --minify
  /srv/opero/venv/bin/python manage.py collectstatic --noinput
  /srv/opero/venv/bin/python manage.py check --deploy'
```

- O `migrate` cria também a tabela da cache (`core/0005`). **Já não é preciso `createcachetable`.**
- O `check --deploy` dá **um só aviso, o `security.W021`** (HSTS sem `preload`). É de propósito: o `preload` é irreversível e só se pede quando se tiver a certeza. Qualquer outro aviso tem de ser lido.
- **Nunca correr `python manage.py demo` nesta base.** Cria grupos e dados de exemplo (`tasca-da-esquina`, etc.). A demonstração tem base e serviço próprios: ver 8.1.

### 5.5 gunicorn como serviço

`/etc/systemd/system/opero.service` (criar com `sudo tee` ou `sudo nano`):

```ini
[Unit]
Description=Opero Rest (gunicorn)
After=network.target postgresql.service

[Service]
User=opero
Group=opero
WorkingDirectory=/srv/opero/app
EnvironmentFile=/srv/opero/app/.env
ExecStart=/srv/opero/venv/bin/gunicorn config.wsgi --workers 3 --bind 127.0.0.1:8000 --access-logfile - --error-logfile -
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now opero
sudo systemctl status opero --no-pager
sudo journalctl -u opero -n 50 --no-pager     # os logs vão para o stdout
curl -s -o /dev/null -w "%{http_code}\n" -H "Host: opero.com.pt" -H "X-Forwarded-Proto: https" http://127.0.0.1:8000/
```

O último comando deve devolver `302` (o redirecionamento do domínio base para `/conta/endereco/`): prova que o `SECURE_SSL_REDIRECT` e o gunicorn estão bem.

## 6. Caddy e o certificado wildcard

O certificado `*.opero.com.pt` só se obtém por **desafio DNS**, e isso pede um Caddy com o módulo do Cloudflare (o pacote `apt` normal não o traz). Faz-se em duas partes: instala-se o Caddy oficial pelo repositório (que já traz o serviço e o utilizador `caddy`) e troca-se o binário por um com o módulo, **sem o `apt` o repor**.

**6.1 Instalar o Caddy oficial** (repositório da documentação do Caddy para Debian e Ubuntu):

```bash
sudo apt -y install debian-keyring debian-archive-keyring apt-transport-https curl gnupg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt -y install caddy
caddy version && systemctl is-active caddy
```

**6.2 Trocar o binário por um com o módulo do Cloudflare** (gerado pelo serviço de compilação do próprio Caddy, cerca de 40 MB):

```bash
curl -fsSL -o /tmp/caddy-custom "https://caddyserver.com/api/download?os=linux&arch=amd64&p=github.com/caddy-dns/cloudflare"
chmod +x /tmp/caddy-custom
/tmp/caddy-custom list-modules | grep -q dns.providers.cloudflare && echo "MODULO OK" || echo "MODULO EM FALTA"
```

Só se disser `MODULO OK`:

```bash
sudo dpkg-divert --divert /usr/bin/caddy.default --rename /usr/bin/caddy
sudo mv /tmp/caddy-custom /usr/bin/caddy.custom
sudo update-alternatives --install /usr/bin/caddy caddy /usr/bin/caddy.default 10
sudo update-alternatives --install /usr/bin/caddy caddy /usr/bin/caddy.custom 50
caddy list-modules | grep -i cloudflare      # deve mostrar dns.providers.cloudflare
```

(O `dpkg-divert` e o `update-alternatives` fazem com que as atualizações do pacote `caddy` não apaguem o binário personalizado. **Depois de uma atualização do pacote, confirmar com `caddy list-modules | grep -i cloudflare`.** Ao atualizar o Caddy, repetir o 6.2 com a versão nova.)

**6.3 O token do Cloudflare para o serviço.** Fica num ficheiro que só o `root` lê. Uma só linha, sem aspas nem espaços:

```bash
sudo nano /etc/caddy/caddy.env
sudo chmod 600 /etc/caddy/caddy.env && sudo ls -l /etc/caddy/caddy.env
```

```
CLOUDFLARE_API_TOKEN=<o token do cofre>
```

Dizer ao serviço do Caddy para o ler:

```bash
sudo mkdir -p /etc/systemd/system/caddy.service.d
sudo tee /etc/systemd/system/caddy.service.d/override.conf >/dev/null <<'EOF'
[Service]
EnvironmentFile=/etc/caddy/caddy.env
EOF
sudo systemctl daemon-reload
```

**6.4 O `/etc/caddy/Caddyfile`.** Substituir **o ficheiro inteiro** (o que vem por defeito deixa linhas soltas que dão «unrecognized directive»):

```bash
sudo tee /etc/caddy/Caddyfile >/dev/null <<'EOF'
opero.com.pt, *.opero.com.pt {
    tls {
        dns cloudflare {env.CLOUDFLARE_API_TOKEN}
    }
    encode zstd gzip
    reverse_proxy 127.0.0.1:8000
}
EOF
```

Validar (o token só existe no ambiente do serviço, por isso o `validate` precisa de o carregar; sem isso diz «API token '' appears invalid»):

```bash
sudo bash -c 'set -a; . /etc/caddy/caddy.env; set +a; caddy validate --config /etc/caddy/Caddyfile'
sudo systemctl restart caddy
sudo journalctl -u caddy -n 40 --no-pager
```

O primeiro certificado demora um ou dois minutos (o log mostra o desafio `dns-01`). Se falhar, o erro está no log do Caddy: normalmente o token (permissões ou zona errada) ou a zona ainda não ativa. **Verificar de fora:** `https://opero.com.pt` redireciona para `/conta/endereco/`, `http://` redireciona (308) para `https://`, um subdomínio sem grupo responde 404, e o cabeçalho `Strict-Transport-Security` aparece.

Um domínio próprio de um cliente (por exemplo `peco.pt` a apontar para o Opero) é **trabalho de depois do piloto**: pede certificados a pedido no Caddy e uma tabela de domínios no código (`plan.md`, secção 12).

## 7. Backups com restauro testado

**O que se guarda:** a base de dados. Não há ficheiros de utilizadores. O `.env` guarda-se à parte, no cofre de palavras-passe (sem ele, não se recupera a chave nem a ligação).

**Regra:** `pg_dump` diário, **cifrado**, guardado 30 dias **noutro sítio** que não a VPS. Decidido a 2026-12-16: **Scaleway Object Storage** (S3, França), noutra empresa e noutra conta que a VPS, para que uma suspensão da conta Hetzner não leve a VPS e os backups de uma vez. Os snapshots do fornecedor da VPS não substituem isto.

**Cifra com `age`** (e não `gpg`): cifra com uma **chave pública** que fica na VPS; só a **chave privada** abre os backups, e essa fica **só no cofre**, nunca na VPS. Quem roubar a VPS ou o bucket não lê nada. O `age` não tem porta-chaves nem rede de confiança para configurar, e falha menos num script.

### 7.1 O destino, no Scaleway (uma vez)

1. Criar um bucket **privado** (nome único no mundo, por isso com sufixo; o atual é `opero-backups-13`) em `fr-par`. Classe **One Zone** chega (os dumps já são cópias).
2. **Regra de ciclo de vida** no bucket: *Expire current versions of objects* aos **30 dias**, sem filtro. Sem ela os backups acumulam-se para sempre, porque o `rclone copy` nunca apaga no destino e a chave não tem permissão para apagar. **Versionamento desligado** (cada backup tem um nome único com data e hora, e nunca se sobrescreve).
3. **IAM:** criar uma *aplicação* só para este fim (`opero-vps-backup`) e uma **política** para ela, limitada ao projeto, com as permissões `ObjectStorageBucketsRead`, `ObjectStorageObjectsRead` e `ObjectStorageObjectsWrite`. **Sem permissão de apagar**: se a VPS for comprometida, não consegue apagar os backups. Gerar uma chave de API para essa aplicação e guardá-la no cofre. Não é a chave da conta, e **não se reutilizam** aplicações ou chaves de outros projetos.

### 7.2 Na VPS

```bash
sudo apt -y install rclone age
sudo -u opero install -d -m 700 /home/opero/.config/rclone
sudo -u opero nano /home/opero/.config/rclone/rclone.conf
sudo chmod 600 /home/opero/.config/rclone/rclone.conf
```

```ini
[scaleway]
type = s3
provider = Scaleway
access_key_id = <do cofre>
secret_access_key = <do cofre>
region = fr-par
endpoint = s3.fr-par.scw.cloud
acl = private
no_check_bucket = true
```

(`no_check_bucket = true` porque a chave não tem permissão para criar buckets: sem isto o `rclone copy` tenta e falha.) Testar:

```bash
sudo -u opero rclone lsd scaleway:
echo teste > /tmp/teste.txt && sudo -u opero rclone copy /tmp/teste.txt scaleway:opero-backups-13/teste/
sudo -u opero rclone ls scaleway:opero-backups-13/teste/
```

(O ficheiro de teste não se apaga com esta chave; a regra dos 30 dias trata dele.)

**A chave de cifra:** gerar o par, guardar a privada no cofre **antes** de a apagar, e deixar na VPS só a pública.

```bash
age-keygen -o /tmp/opero-backup.key
cat /tmp/opero-backup.key        # copiar as 3 linhas para uma nota segura do cofre: «Opero: chave privada dos backups (age)»
grep '^# public key:' /tmp/opero-backup.key | sed 's/^# public key: //' | sudo tee /etc/opero-backup.pub
shred -u /tmp/opero-backup.key && ls /tmp/opero-backup.key     # tem de dizer «No such file»
```

### 7.3 O script e o agendamento

```bash
sudo install -d -o opero -g opero -m 700 /var/backups/opero
sudo -u opero bash -c 'cd /tmp && pg_dump -Fc -d opero | wc -c'      # tem de imprimir um número maior que 0
```

O `pg_dump` corre como o utilizador `opero` e liga-se à base `opero` pelo socket local (sem palavra-passe, por «peer»), por isso o script não lê o `.env`.

```bash
sudo tee /usr/local/bin/opero-backup.sh >/dev/null <<'EOF'
#!/bin/bash
set -euo pipefail
cd /

dir=/var/backups/opero
dia=$(date -u +%Y-%m-%d_%H%M)
final="$dir/opero-$dia.dump.age"
tmp="$dir/.opero-$dia.part"
trap 'rm -f "$tmp"' EXIT

pub=$(cat /etc/opero-backup.pub)

pg_dump -Fc -d opero | age -r "$pub" > "$tmp"
[ -s "$tmp" ] || { echo "backup vazio" >&2; exit 1; }
mv "$tmp" "$final"

find "$dir" -name 'opero-*.dump.age' -mtime +7 -delete

rclone copy "$dir" scaleway:opero-backups-13 --include 'opero-*.dump.age'
echo "backup ok: $final"
EOF
sudo chmod 755 /usr/local/bin/opero-backup.sh
```

- O `cd /` é necessário: sem ele o `find` queixa-se de não poder voltar à pasta de onde se correu (a do `deploy`), sai com erro, e o script pára **antes** de enviar para o Scaleway.
- Escreve primeiro num ficheiro `.part` e só o renomeia no fim, para nunca ficar um backup a meio com cara de bom. A cadeia `pipefail` faz o script parar se o `pg_dump` falhar.
- Guarda **7 dias** na VPS; no Scaleway ficam 30 dias pela regra do bucket.

```bash
sudo -u opero /usr/local/bin/opero-backup.sh        # uma corrida à mão; acaba com «backup ok: ...»
sudo ls -lh /var/backups/opero
sudo -u opero rclone ls scaleway:opero-backups-13 --include 'opero-*'    # o mesmo ficheiro, no Scaleway
```

O agendamento (systemd, todos os dias às 04:30 UTC, com a execução em falta feita no arranque seguinte se a VPS estiver desligada):

```bash
sudo tee /etc/systemd/system/opero-backup.service >/dev/null <<'EOF'
[Unit]
Description=Backup cifrado da base de dados Opero para o Scaleway
After=postgresql.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=opero
Group=opero
ExecStart=/usr/local/bin/opero-backup.sh
EOF
sudo tee /etc/systemd/system/opero-backup.timer >/dev/null <<'EOF'
[Unit]
Description=Backup diário da base de dados Opero

[Timer]
OnCalendar=*-*-* 04:30:00 UTC
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now opero-backup.timer
systemctl list-timers opero-backup.timer --no-pager
sudo systemctl start opero-backup.service           # testar como o systemd o vai correr
sudo journalctl -u opero-backup.service -n 15 --no-pager
```

(O nome do temporizador acaba em `.timer`: com a letra a menos, o `systemctl` procura um serviço.)

- **Ver de vez em quando** que o backup corre sozinho: `sudo journalctl -u opero-backup.service --since yesterday --no-pager` e `sudo -u opero rclone ls scaleway:opero-backups-13 --include 'opero-*'`.
- **Alarme de falha: por fazer.** Um backup que falha em silêncio é o pior. Acrescentar um ping a um monitor gratuito (por exemplo Healthchecks) no fim do script, e `OnFailure=` no serviço.
- Para o restauro, a saída grátis do Scaleway é de 75 GB por mês, muito mais do que os dumps.

### 7.4 O restauro testado

Foi feito **uma vez** e repete-se quando houver dados reais e depois de qualquer mudança no script. A chave privada põe-se na VPS só durante o teste e apaga-se no fim.

```bash
sudo -u opero install -d -m 700 /tmp/restauro
sudo -u opero rclone copy scaleway:opero-backups-13 /tmp/restauro --include 'opero-*'
sudo -u opero install -m 600 /dev/null /tmp/restauro/chave.key
sudo -u opero nano /tmp/restauro/chave.key        # colar as 3 linhas da nota do cofre
sudo -u opero bash -c 'cd /tmp/restauro && f=$(ls -t opero-*.dump.age | head -1) && age -d -i chave.key -o restauro.dump "$f" && ls -lh restauro.dump'
cd /tmp
sudo -u postgres createdb opero_restauro
sudo -u opero cat /tmp/restauro/restauro.dump | sudo -u postgres pg_restore -d opero_restauro --no-owner
for db in opero opero_restauro; do echo "== $db"; sudo -u postgres psql -d $db -tAc "select (select count(*) from accounts_user), (select count(*) from core_organization), (select count(*) from core_restaurant), (select count(*) from django_migrations)"; done
```

As duas linhas de números têm de ser **iguais**. Limpar tudo, incluindo a chave:

```bash
sudo -u postgres dropdb opero_restauro
sudo -u opero shred -u /tmp/restauro/chave.key
sudo rm -rf /tmp/restauro
ls /tmp/restauro        # tem de dizer «No such file or directory»
```

Se o `age -d` disser `no identity matched`, a chave do cofre não é a que cifrou o backup: é exatamente o que este teste quer apanhar.

> Restauro testado em: **2026-12-17** · resultado: **bom**. Descarregado do Scaleway, decifrado com a chave do cofre e restaurado numa base temporária sem erros; utilizadores, grupos, restaurantes e migrações iguais aos da base real (1, 1, 1 e 64). A base só tinha o grupo de teste: **repetir com dados reais** (depois de importar o SAF-T do Peco, por exemplo).

## 8. Primeiro grupo e primeiros utilizadores

Não há comando de onboarding: o grupo cria-se à mão, no admin da plataforma. Foi assim que se fez no primeiro deploy:

1. Criar o superutilizador (o email é o identificador). O comando precisa do ambiente carregado:

```bash
cd /srv/opero/app
sudo -u opero bash -c 'set -a; . ./.env; set +a; /srv/opero/venv/bin/python manage.py createsuperuser'
```

O superutilizador entra em todos os grupos e vê o «Admin da plataforma» no menu da conta.

2. Em `https://opero.com.pt/admin/` (o único acesso ao admin fora de um grupo): criar o **Grupo** (`Organization`), com o **Endereço** (`subdomain`, por exemplo `peco`) e «ativo» ligado, e depois as **casas** (`Restaurant`) desse grupo.
3. Ainda no admin, abrir o **teu utilizador** e, na secção «Opero», preencher a organização, a casa, o perfil **Administrador** e «Admin do grupo». Só assim a tua conta entra no subdomínio do grupo.
4. Abrir `https://<endereço>.opero.com.pt/` e entrar.
5. A partir daí, tudo se faz na aplicação. Os restantes utilizadores **não** se criam no admin: criam-se em «Trabalhadores», com uma palavra-passe provisória (o utilizador muda-a na primeira entrada). **Ativar o tablet** em «Dispositivo», no próprio tablet.

O primeiro grupo criado foi `teste` («Casa de Teste»), só para experimentar. **O grupo do Peco cria-se à parte**, com o endereço certo, sem aproveitar o de teste (ver 8.2). O endereço `teste` passa a ser da demonstração, que tem a sua própria base (ver 8.1).

### 8.1 Demonstração em `teste.opero.com.pt`

**[verificar]** Ainda não foi corrida: corrigir aqui no primeiro uso. Base nova, serviço novo e Caddy a escolher pelo nome; os dados são todos inventados (`manage.py demo`). Serve para o TM e o sócio mostrarem o Opero.

**a) A base.** No `psql` (palavra-passe só com letras e números, do cofre, **diferente** da da base `opero`):

```bash
sudo -u postgres psql
```

```sql
CREATE ROLE opero_demo LOGIN PASSWORD 'TROCAR-POR-UMA-PALAVRA-PASSE-LONGA';
CREATE DATABASE opero_demo OWNER opero_demo ENCODING 'UTF8';
\q
```

**b) O `.env.demo`** em `/srv/opero/app/.env.demo`, `chmod 600`, dono `opero`, nunca no git:

```ini
DJANGO_SETTINGS_MODULE=config.settings.prod
OPERO_ENV_FILE=/srv/opero/app/.env.demo
DJANGO_SECRET_KEY=<outra, gerada como na secção 5.2: diferente da real>
DATABASE_URL=postgres://opero_demo:<palavra-passe>@localhost:5432/opero_demo
DJANGO_ALLOWED_HOSTS=teste.opero.com.pt
DJANGO_CSRF_TRUSTED_ORIGINS=https://teste.opero.com.pt
OPERO_BASE_DOMAIN=opero.com.pt
OPERO_DEMO_PASSWORD=<palavra-passe das contas de demonstração, do cofre; opcional>
```

- **`OPERO_ENV_FILE` é obrigatório.** Sem ele a aplicação lê também o `/srv/opero/app/.env` **real**, e uma variável em falta ou com gralha no `.env.demo` (o `DATABASE_URL`, por exemplo) ligava a demonstração à base real sem avisar. Com ele, o `.env` real não se lê.
- O `.env.demo` está no `.gitignore` (`.env.*`), mas não o copiar para sítio nenhum nem o `git add` à mão.
- O repositório é público: **a palavra-passe das contas não pode ser a `demo1234`** num endereço público. Com `OPERO_DEMO_PASSWORD` fica a que escolher; sem ela, o `repor_demo` gera uma e imprime-a uma vez (guardar no cofre). **Só letras, números, `-` e `_`** (o ficheiro é lido pela shell: um `$`, `#`, `;` ou espaço muda a palavra-passe sem aviso). A gerada já cumpre isto.
- Na demonstração o `admin@tasca.pt` **não é superutilizador** (a palavra-passe é partilhada): todas as contas são do grupo `teste`.

**c) O esquema** (cria também a tabela da cache):

```bash
cd /srv/opero/app
sudo -u opero bash -c 'set -a; . ./.env.demo; set +a; /srv/opero/venv/bin/python manage.py migrate'
```

**d) O serviço** `/etc/systemd/system/opero-demo.service` (igual ao `opero.service`, com outro ambiente e outra porta):

```ini
[Unit]
Description=Opero Rest, demonstração (gunicorn)
After=network.target postgresql.service

[Service]
User=opero
Group=opero
WorkingDirectory=/srv/opero/app
EnvironmentFile=/srv/opero/app/.env.demo
ExecStart=/srv/opero/venv/bin/gunicorn config.wsgi --workers 2 --bind 127.0.0.1:8001 --access-logfile - --error-logfile -
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now opero-demo
sudo systemctl is-active opero-demo
sudo ss -ltnp | grep 8001        # só 127.0.0.1:8001; a porta 8001 nunca se abre no ufw
```

**e) O Caddy.** No `/etc/caddy/Caddyfile` o bloco passa a escolher o serviço pelo nome:

```
opero.com.pt, *.opero.com.pt {
    tls {
        dns cloudflare {env.CLOUDFLARE_API_TOKEN}
    }
    encode zstd gzip
    @demo host teste.opero.com.pt
    handle @demo {
        reverse_proxy 127.0.0.1:8001
    }
    handle {
        reverse_proxy 127.0.0.1:8000
    }
}
```

Validar e reiniciar como na secção 6.4 (`caddy validate` com o `caddy.env` carregado, `systemctl restart caddy`).

**f) Carregar os dados.** Como o utilizador `opero`, com o `.env.demo` carregado:

```bash
cd /srv/opero/app
sudo -u opero bash -c 'set -a; . ./.env.demo; set +a; /srv/opero/venv/bin/python manage.py repor_demo'
sudo systemctl restart opero-demo
```

O comando apaga tudo na base e volta a carregar o `demo` (Tasca da Esquina e Tasca da Ribeira, no grupo `teste`). Se não houver `OPERO_DEMO_PASSWORD`, imprime `Palavra-passe: ...`: guardar no cofre. Contas: `admin@tasca.pt`, `gerente@tasca.pt`, `stock@tasca.pt`, `marta@tasca.pt` e `dono@tasca.pt` (Admin do grupo). Se o comando falhar a meio, a base fica vazia ou a meio: corrigir a causa e repetir.

**g) Repor mais tarde** (as vendas inventadas vão «do dia 1 do mês passado até ontem» e envelhecem): o mesmo comando do passo f e reiniciar o `opero-demo`.

**h) A recusa.** O `repor_demo` **recusa** qualquer base cujo nome não acabe em `_demo`: se alguma vez se correr com o `.env` real, dá erro e não apaga nada. Mesmo assim, **nunca** o correr com o `.env` real carregado.

### 8.2 Peco limpo em `peco.opero.com.pt`

O Peco fica na base real (`opero`), **sem dados**: só mostra que o endereço já existe. No admin da plataforma (`https://opero.com.pt/admin/`):

1. Criar o Grupo «Peco», com o endereço `peco` e «ativo» ligado.
2. Criar as casas «Peco no Mercado» (`peco-no-mercado`) e «Peco no Foco» (`peco-no-foco`) nesse grupo.
3. Mover a conta do TM para o grupo `peco`, como Admin do grupo (como no passo 3 da secção 8).
4. Desativar o grupo `teste` que está na base real (está vazio; o endereço passou para a demonstração).

Depois do passo 4, a página do endereço em `opero.com.pt/conta/endereco/` já **não encontra `teste`** (a pesquisa é na base real): quem vir a demonstração recebe o endereço direto, `https://teste.opero.com.pt/`.

Não se importa nada nem se corre o `demo`. Quando houver SAF-T do Peco, importa-se aí (Vendas → Importar).

Lembrar a regra: **cada cliente fica no endereço que escolher**, porque o tablet ativado e a PWA instalada ficam presos ao endereço. Confirmar o `subdomain` com o cliente antes de ativar os tablets.

## 9. Atualizar (cada deploy seguinte)

**[verificar]** Esta secção ainda não foi corrida: corrigir aqui no primeiro deploy seguinte.

```bash
cd /srv/opero/app
sudo -u opero /usr/local/bin/opero-backup.sh    # backup antes de migrar (ver secção 7)
sudo -u opero git fetch --tags && sudo -u opero git checkout <tag-ou-main>
sudo -u opero /srv/opero/venv/bin/pip install -r requirements.txt
sudo -u opero bash -c 'set -a; . ./.env; set +a
  /srv/opero/venv/bin/python manage.py migrate
  /srv/opero/venv/bin/python manage.py css --minify
  /srv/opero/venv/bin/python manage.py collectstatic --noinput'
sudo systemctl restart opero
```

A demonstração usa o mesmo código: depois do `migrate` da base real, fazer o mesmo com o `.env.demo` (`sudo -u opero bash -c 'set -a; . ./.env.demo; set +a; /srv/opero/venv/bin/python manage.py migrate'`) e `sudo systemctl restart opero-demo`. O `collectstatic` e o `css` são comuns às duas.

- **Marcar cada versão em produção com uma tag** (`git tag deploy-2026-12-20`), para saber a que voltar.
- **Reverter** o código é trocar de tag e reiniciar. Reverter **migrações** não é automático: se uma migração nova já mexeu em dados, restaura-se o backup feito antes de migrar.
- Os tablets e os telemóveis recebem o JavaScript e o CSS novos no pedido seguinte. A PWA guarda a casca no service worker; confirmar no primeiro deploy com a PWA instalada que a versão nova aparece **[verificar]**.
- Deploy **fora do serviço** (não ao almoço nem ao jantar) enquanto o quiosque for o único ponto de marcação.

## 10. Vigilância

- **Monitor de disponibilidade** gratuito (por exemplo UptimeRobot) a abrir `https://<endereço-do-grupo>.opero.com.pt/conta/entrar/` de 5 em 5 minutos, com aviso por email ou telemóvel. (No domínio base `opero.com.pt/`, a resposta é um redirecionamento para a página do endereço, por isso o teste é mais fiável num subdomínio de um grupo real.) **Por fazer.**
- **Sentry**: com `SENTRY_DSN` no `.env`, os erros de produção chegam lá, sem dados pessoais nem variáveis locais. **Por fazer** (o `SENTRY_DSN` ainda não está no `.env`).
- **Logs**: `sudo journalctl -u opero`, `sudo journalctl -u caddy` e `sudo journalctl -u opero-backup.service`.
- **Disco e RAM**: ver o espaço (`df -h`) de vez em quando. A base é pequena; os backups locais acumulam só 7 dias.
- **Atualizações de segurança** do sistema: o `unattended-upgrades` trata. Reiniciar a máquina quando o kernel pedir (`ls /var/run/reboot-required`), fora do serviço.

## 11. Lista de verificação do primeiro deploy

- [x] Zona do Cloudflare **Active**; os registos `@` e `*` apontam à VPS.
- [x] `https://opero.com.pt/` e `https://qualquer.opero.com.pt/` respondem com HTTPS válido (certificado wildcard). Feito a 2026-12-17.
- [x] `check --deploy` sem avisos por explicar (só o `security.W021`).
- [x] Entrar como Admin do grupo no subdomínio (`teste.opero.com.pt`, 2026-12-17).
- [ ] Ativar um tablet de teste e picar (entrada, pausa, saída).
- [ ] O colaborador de teste entra na app a 375px e instala a PWA.
- [ ] Importar um SAF-T pequeno (Vendas → Importar).
- [ ] **[verificar]** A demonstração responde em `https://teste.opero.com.pt/` (base `opero_demo`, secção 8.1) e o `repor_demo` recusa a base `opero`.
- [ ] **[verificar]** `https://peco.opero.com.pt/` mostra o ecrã de entrada e o grupo tem as duas casas sem dados (secção 8.2).
- [x] Um backup corre pelo temporizador e **um restauro foi testado** (2026-12-17, secção 7.4). Falta ver a primeira corrida automática das 04:30.
- [ ] O monitor avisa quando o serviço está em baixo (parar o `opero` um minuto e ver o aviso chegar).
- [ ] O `.env` está guardado no cofre, fora da VPS. A chave privada dos backups já está (nota «Opero: chave privada dos backups (age)»).

## 12. Fora do âmbito do piloto

- **Envio de emails** (recuperação de palavra-passe, avisos): ainda não há. A palavra-passe esquecida resolve-se com uma provisória gerada pelo gerente.
- **Alta disponibilidade** e réplicas: uma máquina chega para o piloto. A saída, se a operação pesar, é uma PaaS europeia (Scalingo ou Clever Cloud), com Postgres gerido, **desde que aceite domínio wildcard próprio** (confirmar antes).
- **Domínio próprio do cliente** e página pública por empresa (landing page): depois do piloto.
