# Deploy do Opero Rest

> Runbook da decisão de 2026-12-16 (`plan.md`, secção 12): **uma VPS na UE com Caddy, gunicorn e PostgreSQL 16 na mesma máquina**, um subdomínio por empresa, `opero.com.pt` com o DNS no Cloudflare.
> Escrito antes do primeiro deploy: o que não foi ainda experimentado está marcado com **[verificar]**. Corrigir este ficheiro na hora, quando um passo não bater certo.

## 0. O que fica de pé

```
Internet ──► Caddy (80/443, certificado wildcard)
                └─► gunicorn (127.0.0.1:8000, 3 workers)
                        └─► PostgreSQL 16 (localhost)
Cloudflare: só o DNS (nuvem cinzenta, sem proxy)
```

- **Sem fila de tarefas, sem Redis, sem volume de ficheiros enviados.** O código não guarda uploads (não há `FileField` nem `ImageField`). A cache partilhada é a tabela `opero_cache` na própria base, criada pelo `migrate`.
- **Os estáticos** são servidos pelo whitenoise, dentro do gunicorn. O Caddy só faz o HTTPS e o proxy.
- **Dois nomes de domínio** chegam ao mesmo gunicorn: `opero.com.pt` (só a página do endereço) e `<endereço>.opero.com.pt` (cada grupo).

## 1. Antes de começar (o que tem de existir)

- [ ] `opero.com.pt` delegado ao Cloudflare e a zona **Active** no Cloudflare (`Resolve-DnsName opero.com.pt -Type NS` devolve os nameservers do Cloudflare).
- [ ] Conta na Hetzner (já existe) e a tua chave SSH pública. A VPS é **nova e só do Opero** (não partilha máquina com outro projeto).
- [ ] Um **token da API do Cloudflare** só com `Zone → DNS → Edit` e só nesta zona. Serve ao Caddy para provar o domínio ao pedir o certificado wildcard. Não é a chave global.
- [ ] Conta no **Scaleway** (Object Storage, região Paris `fr-par` ou Amesterdão `nl-ams`) para os backups, fora da conta Hetzner (secção 7), e aceitar o acordo de tratamento de dados (DPA) dele, porque os backups têm dados pessoais de trabalhadores.
- [ ] O PR com este ficheiro fundido na `main`, e o CI (SQLite, PostgreSQL e CSS) verde.

## 2. A máquina

1. Criar a VPS na região da UE com **Ubuntu 24.04 LTS**, 2 vCPU e 4 GB de RAM chegam para um piloto com duas casas. Na Hetzner é o tipo **CX23** (cerca de 5,49 € + 0,50 € de IPv4, sem IVA, a confirmar no painel), em Falkenstein ou Nuremberga; se estiver esgotado, escolher outro local UE. Ativar o IPv4 e o IPv6, **os backups automáticos do fornecedor** (snapshots) e a tua chave SSH. Sem palavra-passe de root.
2. Firewall (no fornecedor e no `ufw`): só **22**, **80** e **443**.
3. Primeiro acesso e endurecimento básico:

```bash
adduser --disabled-password opero          # utilizador da aplicação (sem login por palavra-passe)
adduser deploy && usermod -aG sudo deploy  # ou usar o teu utilizador; copiar a chave SSH para ele
# /etc/ssh/sshd_config: PermitRootLogin no · PasswordAuthentication no
systemctl restart ssh
apt update && apt -y upgrade
apt -y install unattended-upgrades ufw fail2ban
ufw allow 22 && ufw allow 80 && ufw allow 443 && ufw enable
```

4. Fuso horário não importa (o Django usa `Europe/Lisbon`), mas deixar a máquina em UTC.

## 3. DNS no Cloudflare

Com a zona ativa, criar (todos **DNS only**, nuvem cinzenta):

| Tipo | Nome | Conteúdo |
|---|---|---|
| A | `@` | IPv4 da VPS |
| A | `*` | IPv4 da VPS |
| AAAA | `@` e `*` | IPv6 da VPS, se o usares |

Porquê sem proxy: o Caddy trata do certificado e do HTTPS diretamente, e o proxy do Cloudflare introduz uma segunda camada de TLS e de cache que ainda não é preciso testar. **[verificar]** se mais tarde se quiser o proxy, o modo SSL tem de ser «Full (strict)».

## 4. PostgreSQL 16

```bash
apt -y install postgresql postgresql-contrib   # o Ubuntu 24.04 traz a versão 16
sudo -u postgres psql <<'SQL'
CREATE ROLE opero LOGIN PASSWORD 'TROCAR-POR-UMA-PALAVRA-PASSE-LONGA';
CREATE DATABASE opero OWNER opero ENCODING 'UTF8';
SQL
```

- O PostgreSQL só escuta em `localhost` (é o padrão). Não abrir a porta 5432 no firewall.
- `DATABASE_URL=postgres://opero:<palavra-passe>@localhost:5432/opero`
- A palavra-passe com caracteres especiais tem de ir codificada no URL (`%40` para `@`, e assim por diante). Mais simples: gerar uma só com letras e números.

## 5. A aplicação

### 5.1 Código e ambiente

```bash
apt -y install python3.12 python3.12-venv python3-dev libpq-dev git curl
mkdir -p /srv/opero && chown opero:opero /srv/opero
sudo -u opero git clone https://github.com/TMarrana/opero_rest.git /srv/opero/app
cd /srv/opero/app
sudo -u opero python3.12 -m venv /srv/opero/venv
sudo -u opero /srv/opero/venv/bin/pip install -r requirements.txt
```

(`requirements.txt`, não o `requirements-dev.txt`: sem pytest nem ruff em produção.) O repositório está público no GitHub, por isso o `git clone` não pede credenciais. **Se passar a privado, a VPS precisa de uma deploy key só de leitura.**

### 5.2 O ficheiro `.env`

Em `/srv/opero/app/.env`, `chmod 600`, dono `opero`. Nunca entra no git.

```ini
DJANGO_SETTINGS_MODULE=config.settings.prod
DJANGO_SECRET_KEY=<gerar, ver abaixo>
DATABASE_URL=postgres://opero:<palavra-passe>@localhost:5432/opero
DJANGO_ALLOWED_HOSTS=.opero.com.pt
DJANGO_CSRF_TRUSTED_ORIGINS=https://*.opero.com.pt
OPERO_BASE_DOMAIN=opero.com.pt
SENTRY_DSN=<opcional, o DSN do projeto no Sentry>
```

Gerar a chave:

```bash
/srv/opero/venv/bin/python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

Notas:
- `prod.py` não arranca sem `DJANGO_SECRET_KEY` e sem `DJANGO_ALLOWED_HOSTS`. É de propósito.
- `SECURE_SSL_REDIRECT` está ligado e o `prod.py` confia no `X-Forwarded-Proto`. O Caddy envia-o por defeito. **Se o gunicorn for acedido por HTTP direto, entra em ciclo de redirecionamentos.** Escuta só em `127.0.0.1`.
- O HSTS inclui os subdomínios (30 dias). Nenhum subdomínio de `opero.com.pt` pode ficar sem HTTPS.
- Subdomínios reservados que um grupo não pode usar (`core/validators.py`): `app`, `www`, `admin`, `api`, `static`, `media`, `mail`, `email`, `ftp`, `suporte`.

### 5.3 O CSS

O `static/css/app.css` **não está no git**: constrói-se em cada deploy. O binário é o mesmo do CI (v3.4.17, Linux x64):

```bash
sudo -u opero mkdir -p /srv/opero/app/tools
sudo -u opero curl -fsSL -o /srv/opero/app/tools/tailwindcss \
  https://github.com/tailwindlabs/tailwindcss/releases/download/v3.4.17/tailwindcss-linux-x64
sudo -u opero chmod +x /srv/opero/app/tools/tailwindcss
```

(O `tools/tailwindcss.exe` do Windows não serve. O comando `css` escolhe `tools/tailwindcss` em Linux.)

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
- O `check --deploy` pode avisar de coisas que o `prod.py` já trata atrás do proxy. Ler cada aviso e só ignorar os que se explicam.
- **Nunca correr `python manage.py demo` nesta base.** Cria grupos e dados de exemplo (`tasca-da-esquina`, etc.). Para uma demonstração, usar outra base e outro subdomínio.

### 5.5 gunicorn como serviço

`/etc/systemd/system/opero.service`:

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
systemctl daemon-reload && systemctl enable --now opero
systemctl status opero --no-pager
journalctl -u opero -n 50 --no-pager     # os logs vão para o stdout
```

## 6. Caddy e o certificado wildcard

O certificado `*.opero.com.pt` só se obtém por **desafio DNS**, e isso pede um Caddy com o módulo do Cloudflare (o pacote `apt` normal não o traz).

1. Descarregar o binário já construído em https://caddyserver.com/download, escolhendo a plataforma Linux amd64 e o módulo `github.com/caddy-dns/cloudflare`, **[verificar]** ou construí-lo com `xcaddy build --with github.com/caddy-dns/cloudflare`.
2. Instalar em `/usr/local/bin/caddy`, criar o utilizador e o serviço systemd do Caddy segundo a documentação oficial ("Install → Linux service"), e pôr o token numa variável de ambiente do serviço: `CLOUDFLARE_API_TOKEN=...` (ficheiro `/etc/caddy/caddy.env`, `chmod 600`).
3. `/etc/caddy/Caddyfile`:

```caddy
opero.com.pt, *.opero.com.pt {
    tls {
        dns cloudflare {env.CLOUDFLARE_API_TOKEN}
    }
    encode zstd gzip
    reverse_proxy 127.0.0.1:8000
}
```

```bash
caddy validate --config /etc/caddy/Caddyfile
systemctl restart caddy && journalctl -u caddy -n 50 --no-pager
```

O primeiro certificado demora um minuto. Se falhar, o erro está no log do Caddy: normalmente o token (permissões ou zona errada) ou a zona ainda não ativa.

Um domínio próprio de um cliente (por exemplo `peco.pt` a apontar para o Opero) é **trabalho de depois do piloto**: pede certificados a pedido no Caddy e uma tabela de domínios no código (`plan.md`, secção 12).

## 7. Backups com restauro testado

**O que se guarda:** a base de dados. Não há ficheiros de utilizadores. O `.env` guarda-se à parte, num cofre de palavras-passe (sem ele, não se recupera a chave nem a ligação).

**Regra:** `pg_dump` diário, **cifrado**, guardado 30 dias **noutro sítio** que não a VPS. Decidido a 2026-12-16: **Scaleway Object Storage** (S3, França), noutra empresa e noutra conta que a VPS, para que uma suspensão da conta Hetzner não leve a VPS e os backups de uma vez. Os snapshots do fornecedor da VPS não substituem isto.

**Preparar o destino (uma vez, no painel do Scaleway):**

1. Criar um bucket privado (por exemplo `opero-backups`) em `fr-par` ou `nl-ams`. Classe **One Zone** chega (os dumps já são cópias); **Multi-AZ** se quiseres mais resistência, por poucos cêntimos.
2. Criar uma **regra de ciclo de vida** no bucket que apaga objetos com mais de 30 dias.
3. Criar uma chave de acesso de um utilizador de aplicação (IAM) **só com permissão neste bucket**, e não a chave da conta. Essa chave fica só na VPS.
4. Ativar **versionamento** (ou bloqueio de objetos) se a classe de armazenamento o permitir, para que um erro ou intrusão na VPS não apague os backups [verificar na documentação do Scaleway].
5. Configurar o `rclone` com o utilizador `opero` (`rclone config`, tipo `s3`, fornecedor `Scaleway`, endpoint `s3.fr-par.scw.cloud` e região `fr-par`; ou `s3.nl-ams.scw.cloud` e `nl-ams`). O ficheiro fica em `~/.config/rclone/rclone.conf` com `chmod 600`. Testar: `rclone lsd scaleway:` e `rclone copy teste.txt scaleway:opero-backups`.

```bash
# /usr/local/bin/opero-backup.sh   (chmod 700, dono opero)
set -euo pipefail
dia=$(date +%F)
pg_dump -Fc "postgres://opero:<palavra-passe>@localhost:5432/opero" \
  | gpg --batch --yes --encrypt --recipient <ID-DA-CHAVE-DE-BACKUP> \
  > /var/backups/opero/opero-$dia.dump.gpg
find /var/backups/opero -name 'opero-*.dump.gpg' -mtime +30 -delete
# enviar para fora da VPS (Scaleway Object Storage, remoto "scaleway" do rclone):
rclone copy /var/backups/opero scaleway:opero-backups --include 'opero-*.dump.gpg'
```

- Agendar com `cron` ou com um `systemd timer`, todos os dias fora das horas de serviço (por exemplo às 04:30).
- A chave **privada** do gpg fica fora da VPS. Quem tiver o backup e a chave lê os dados de todos os trabalhadores.
- O destino apaga ao fim de 30 dias pela regra de ciclo de vida do bucket (passo 2 acima). O `rclone copy` nunca apaga no destino, por isso a regra do bucket é obrigatória.
- Para o restauro, descarregar o ficheiro com `rclone copy scaleway:opero-backups/opero-AAAA-MM-DD.dump.gpg .` (a saída grátis do Scaleway é de 75 GB por mês, muito mais do que os dumps).
- **Ver o alarme de falha:** um backup que falha em silêncio é o pior. Fazer o script avisar (por exemplo, um ping a um monitor gratuito só no fim do sucesso).

### O restauro testado (obrigatório antes do piloto)

Fazer **uma vez** e escrever aqui a data e o resultado:

```bash
createdb -U postgres opero_restauro
gpg --decrypt opero-AAAA-MM-DD.dump.gpg | pg_restore -U postgres -d opero_restauro --no-owner
DATABASE_URL=postgres://...opero_restauro  python manage.py migrate --check
DATABASE_URL=postgres://...opero_restauro  python manage.py check
```

Comparar a contagem de linhas de duas ou três tabelas com a base real (trabalhadores, registos de ponto, movimentos de stock). Depois apagar a base de restauro: `dropdb -U postgres opero_restauro`.

> Restauro testado em: **(por fazer)** · resultado: **(por fazer)**

## 8. Primeiro grupo e primeiros utilizadores

Não há comando de onboarding: o grupo cria-se à mão, no admin da plataforma. **[verificar] os passos exatos no primeiro deploy, e corrigir aqui.**

1. `python manage.py createsuperuser` (o email é o identificador). O superutilizador entra em todos os grupos e vê o «Admin da plataforma» no menu da conta.
2. Em `https://opero.com.pt/admin/` (o único acesso ao admin fora de um grupo): criar a **Organization** (grupo), com o `subdomain` (por exemplo `peco`) e `is_active` ligado, e depois os **Restaurant** (as casas) desse grupo.
3. Criar o utilizador **Admin do grupo** e o respetivo acesso (Membership) às casas.
4. Abrir `https://peco.opero.com.pt/` e entrar com esse utilizador.
5. A partir daí, tudo se faz na aplicação: trabalhadores, áreas, casas, contas da app e códigos de ponto. **Ativar o tablet** em «Dispositivo», no próprio tablet.

Lembrar a regra: **cada cliente fica no endereço que escolher**, porque o tablet ativado e a PWA instalada ficam presos ao endereço. Confirmar o `subdomain` com o cliente antes de ativar os tablets.

## 9. Atualizar (cada deploy seguinte)

```bash
cd /srv/opero/app
/usr/local/bin/opero-backup.sh                  # backup antes de migrar (ver secção 7)
sudo -u opero git fetch --tags && sudo -u opero git checkout <tag-ou-main>
sudo -u opero /srv/opero/venv/bin/pip install -r requirements.txt
sudo -u opero bash -c 'set -a; . ./.env; set +a
  /srv/opero/venv/bin/python manage.py migrate
  /srv/opero/venv/bin/python manage.py css --minify
  /srv/opero/venv/bin/python manage.py collectstatic --noinput'
systemctl restart opero
```

- **Marcar cada versão em produção com uma tag** (`git tag deploy-2026-12-20`), para saber a que voltar.
- **Reverter** o código é trocar de tag e reiniciar. Reverter **migrações** não é automático: se uma migração nova já mexeu em dados, restaura-se o backup feito antes de migrar.
- Os tablets e os telemóveis recebem o JavaScript e o CSS novos no pedido seguinte. A PWA guarda a casca no service worker; confirmar no primeiro deploy com a PWA instalada que a versão nova aparece **[verificar]**.
- Deploy **fora do serviço** (não ao almoço nem ao jantar) enquanto o quiosque for o único ponto de marcação.

## 10. Vigilância

- **Monitor de disponibilidade** gratuito (por exemplo UptimeRobot) a abrir `https://<endereço-do-grupo>.opero.com.pt/conta/entrar/` de 5 em 5 minutos, com aviso por email ou telemóvel. (No domínio base `opero.com.pt/`, a resposta é um redireccionamento para a página do endereço, por isso o teste é mais fiável num subdomínio de um grupo real.)
- **Sentry**: com `SENTRY_DSN` no `.env`, os erros de produção chegam lá, sem dados pessoais nem variáveis locais.
- **Logs**: `journalctl -u opero` e `journalctl -u caddy`.
- **Disco e RAM**: ver o espaço (`df -h`) de vez em quando. A base é pequena, mas os backups locais acumulam 30 dias.
- **Atualizações de segurança** do sistema: o `unattended-upgrades` trata. Reiniciar a máquina quando o kernel pedir, fora do serviço.

## 11. Lista de verificação do primeiro deploy

- [ ] Zona do Cloudflare **Active**; os registos `@` e `*` apontam à VPS.
- [ ] `https://opero.com.pt/` e `https://qualquer.opero.com.pt/` respondem com HTTPS válido (certificado wildcard).
- [ ] `check --deploy` sem avisos por explicar.
- [ ] Entrar como Admin do grupo no subdomínio do cliente.
- [ ] Ativar um tablet de teste e picar (entrada, pausa, saída).
- [ ] O colaborador de teste entra na app a 375px e instala a PWA.
- [ ] Importar um SAF-T pequeno (Vendas → Importar).
- [ ] Um backup corre sozinho e **um restauro foi testado**, com a data na secção 7.
- [ ] O monitor avisa quando o serviço está em baixo (parar o `opero` um minuto e ver o aviso chegar).
- [ ] O `.env` e a chave do gpg estão guardados fora da VPS.

## 12. Fora do âmbito do piloto

- **Envio de emails** (recuperação de palavra-passe, avisos): ainda não há. A palavra-passe esquecida resolve-se com uma provisória gerada pelo gerente.
- **Alta disponibilidade** e réplicas: uma máquina chega para o piloto. A saída, se a operação pesar, é uma PaaS europeia (Scalingo ou Clever Cloud), com Postgres gerido, **desde que aceite domínio wildcard próprio** (confirmar antes).
- **Domínio próprio do cliente** e página pública por empresa (landing page): depois do piloto.
