# Demonstração em `teste.opero.com.pt` e Peco limpo — Plano de execução

> **Para quem executa:** usar superpowers:subagent-driven-development ou superpowers:executing-plans, tarefa a tarefa. Os passos usam caixas `- [ ]`. **O commit é do TM** (regra do projeto): onde o plano diz «entregar», parar e deixar o TM fazer o commit e o PR.

**Objetivo:** pôr `teste.opero.com.pt` numa base de dados nova e separada, com dados inventados e reposição por comando, e `peco.opero.com.pt` vazio na base real.

**Arquitetura:** segunda base `opero_demo` no mesmo PostgreSQL e segundo serviço gunicorn (porta 8001) com o mesmo código e um `.env.demo`; o Caddy escolhe o serviço pelo nome do endereço. No código mudam só o comando `demo` (endereço e palavra-passe configuráveis) e um comando novo `repor_demo` que só corre em bases cujo nome acaba em `_demo`.

**Tecnologias:** Django 5.2 (comandos de gestão), pytest, PostgreSQL 16, systemd, Caddy.

**Desenho:** `docs/superpowers/specs/2026-12-27-demonstracao-e-peco-design.md`

## Restrições globais

- Textos, mensagens e comentários em português europeu; nomes de código no estilo do projeto (`demo.py`, `test_*.py`).
- `DJANGO_SETTINGS_MODULE=config.settings.prod` nos serviços; `prod.py` não arranca sem `DJANGO_SECRET_KEY` e `DJANGO_ALLOWED_HOSTS`.
- Segredos (palavras-passe das bases, chave secreta) nunca no git nem no chat: vão para o `.env.demo` e para o cofre.
- A porta 8001 só escuta em `127.0.0.1`; o `ufw` continua só com 22, 80 e 443.
- Nunca correr `demo` nem `repor_demo` na base `opero`.
- O CI (SQLite, PostgreSQL e CSS) tem de ficar verde: os testes novos têm de passar nas duas bases.
- Sem commits do Claude: entregar ao TM.

## Pontos de atenção

Entradas ou condições que o desenho implica mas que nenhuma tarefa de «feliz caminho» cobre; cada uma tem o teste na tarefa dona do código.

1. `repor_demo` lançado por engano com a `.env` real (`DATABASE_URL` da `opero`): tem de recusar e não apagar nada (Tarefa 2).
2. Restos de outros grupos na base de demonstração: depois da reposição só existe o grupo `teste` (Tarefa 2).
3. Reposição duas vezes seguidas: acaba bem e deixa uma só Esquina e uma só Ribeira (Tarefa 2).
4. A palavra-passe vinda de `OPERO_DEMO_PASSWORD` nunca aparece na saída (o `journalctl` guarda-a); a gerada aparece uma vez (Tarefa 2).
5. Endereço inválido ou reservado (`www`) em `--endereco`: erro claro e nada escrito (Tarefa 1).

---

### Tarefa 1: `demo` com `--endereco` e `--password`

**Ficheiros:**
- Modificar: `core/management/commands/demo.py`
- Testar: `tests/test_repor_demo.py` (novo; leva também os testes da Tarefa 2)

**Interfaces:**
- Produz: `call_command("demo", endereco: str | None = None, password: str | None = None, forcar=True)`. Sem opções, o comportamento de hoje fica igual (grupo com o endereço tirado do nome, palavra-passe `demo1234`). A palavra-passe efetiva é `password` → variável de ambiente `OPERO_DEMO_PASSWORD` → `"demo1234"`.

- [ ] **Passo 1: criar o ramo** `git switch -c demonstracao-e-peco` (a partir da `main` limpa).
- [ ] **Passo 2: escrever os testes que falham** em `tests/test_repor_demo.py` (`pytestmark`/fixture `db` como nos outros ficheiros):
  - `test_demo_com_endereco_poe_o_endereco_no_grupo`: `call_command("demo", verbosity=0, forcar=True, endereco="teste")` duas vezes; `Organization.objects.get().subdomain == "teste"` e `Organization.objects.count() == 1`.
  - `test_demo_recusa_endereco_reservado`: `endereco="www"` levanta `CommandError` com «endereço» na mensagem e `Restaurant.objects.exists()` é falso.
  - `test_demo_usa_a_palavra_passe_dada`: `password="outra-palavra-123"`; `gerente@tasca.pt` e `dono@tasca.pt` fazem `check_password("outra-palavra-123")`.
  - `test_demo_sem_opcoes_mantem_demo1234`: com `monkeypatch.delenv("OPERO_DEMO_PASSWORD", raising=False)`, `gerente@tasca.pt` faz `check_password("demo1234")`.
  - `test_demo_lê_a_palavra_passe_do_ambiente`: `monkeypatch.setenv("OPERO_DEMO_PASSWORD", "do-ambiente-123")` e a opção ausente → `check_password("do-ambiente-123")`.
- [ ] **Passo 3: correr e ver falhar:** `pytest tests/test_repor_demo.py -v` → falham (opções desconhecidas).
- [ ] **Passo 4: implementar em `demo.py`.** `add_arguments` ganha `--endereco` e `--password` (default `None`). No início do `handle`, depois da guarda do `DEBUG`, valida o endereço com `core.validators.validate_subdomain` (apanhar `ValidationError` e levantar `CommandError(f"Endereço inválido: ...")`), **antes de escrever na base**. Guardar a palavra-passe efetiva em `self.password` e usá-la onde hoje se usa `PASSWORD` (`utilizador()` e `dono` em `_segunda_casa`); a constante `PASSWORD = "demo1234"` fica como valor por omissão. Em `_segunda_casa`, depois de renomear o grupo, se houver `endereco`, fazer `grupo.subdomain = endereco; grupo.full_clean(); grupo.save(update_fields=["subdomain", "updated_at"])` (o `full_clean` apanha um endereço já usado por outro grupo → `CommandError`). Na mensagem final, só mostrar a palavra-passe se for a por omissão; caso contrário, escrever «palavra-passe definida por si».
- [ ] **Passo 5: correr** `pytest tests/test_repor_demo.py tests/test_producao.py tests/test_staff.py -v` → tudo a passar (os testes antigos do `demo` incluídos).

---

### Tarefa 2: comando `repor_demo`

**Ficheiros:**
- Criar: `core/management/commands/repor_demo.py`
- Testar: `tests/test_repor_demo.py`

**Interfaces:**
- Consome: `demo` com `endereco` e `password` (Tarefa 1).
- Produz: `eh_base_de_demonstracao(nome) -> bool` (verdadeiro se `str(nome)` acaba em `_demo`) e `call_command("repor_demo")`: recusa com `CommandError` (mensagem com «_demo») se `eh_base_de_demonstracao(connection.settings_dict["NAME"])` for falso; senão corre `flush` sem perguntar, depois `demo` com `forcar=True, endereco="teste"`, `password` = `OPERO_DEMO_PASSWORD` ou `secrets.token_urlsafe(9)`, e `stdout` do próprio comando. Se a palavra-passe foi gerada, imprime uma linha `Palavra-passe: <valor>`; se veio do ambiente, não a imprime.

- [ ] **Passo 1: escrever os testes que falham** (no mesmo ficheiro; os que apagam usam `monkeypatch.setattr(repor_demo, "eh_base_de_demonstracao", lambda nome: True)`, porque a base dos testes não acaba em `_demo`):
  - `test_eh_base_de_demonstracao` (parametrizado): `"opero_demo"` e `"/x/opero_demo"` → verdadeiro; `"opero"`, `"demo"`, `"opero_demonstracao"`, `"opero_demo_antiga"` → falso.
  - `test_repor_demo_recusa_a_base_que_nao_e_de_demonstracao`: criar `Organization(name="Real")`, `call_command("repor_demo")` levanta `CommandError` com «_demo», e o grupo «Real» continua lá (ponto de atenção 1).
  - `test_repor_demo_deixa_so_a_demonstracao`: criar `Organization(name="Resto")`, definir `OPERO_DEMO_PASSWORD="palavra-de-teste-1"`, correr; `list(Organization.objects.values_list("subdomain", flat=True)) == ["teste"]` e `gerente@tasca.pt` faz `check_password("palavra-de-teste-1")` (ponto 2).
  - `test_repor_demo_duas_vezes_seguidas`: correr duas vezes; uma só `tasca-da-esquina`, uma só `tasca-da-ribeira`, um só `Organization` (ponto 3).
  - `test_repor_demo_gera_e_imprime_a_palavra_passe`: sem variável, `stdout=StringIO()`; a regex `Palavra-passe: (\S+)` apanha um valor diferente de `demo1234` que `gerente@tasca.pt` aceita (ponto 4).
  - `test_repor_demo_nao_imprime_a_palavra_passe_do_ambiente`: com variável, `"palavra-de-teste-1" not in saida` (ponto 4).
- [ ] **Passo 2: correr e ver falhar:** `pytest tests/test_repor_demo.py -v` → falha (comando inexistente).
- [ ] **Passo 3: implementar** `repor_demo.py` como descrito nas Interfaces. O `flush` repõe a base como acabada de migrar (as migrações de dados do projeto só convertem dados existentes; o `flush` não toca em `django_migrations` nem na tabela da cache).
- [ ] **Passo 4: correr** `pytest tests/test_repor_demo.py -v`. Se o `flush` não correr dentro da transação do fixture `db` (SQLite), trocar para `transactional_db` nos testes que o chamam.
- [ ] **Passo 5: suite completa e lint:** `pytest -q` e `ruff check .` → verdes.
- [ ] **Passo 6: entregar ao TM** (mensagem sugerida: «repor_demo e opções do demo: base de demonstração separada») e deixar o PR por abrir ligação `compare`.

---

### Tarefa 3: `deploy.md` com a demonstração e o Peco

**Ficheiros:**
- Modificar: `docs/deploy.md`

**Interfaces:**
- Produz: subsecções **8.1 Demonstração em `teste.opero.com.pt`** e **8.2 Peco limpo** (sem renumerar as secções), que a Tarefa 4 segue à letra.

- [ ] **Passo 1: secção 0:** acrescentar ao diagrama a segunda instância (`teste.opero.com.pt` → gunicorn `127.0.0.1:8001` → base `opero_demo`) e uma linha a dizer que os backups só cobrem a `opero`.
- [ ] **Passo 2: secção 5.4:** a frase «Para uma demonstração, usar outra base e outro subdomínio» passa a apontar para 8.1.
- [ ] **Passo 3: escrever 8.1** com, por ordem: (a) criar o utilizador e a base `opero_demo` no `psql` (palavra-passe só com letras e números, do cofre); (b) `.env.demo` em `/srv/opero/app`, `chmod 600`, dono `opero`, com `DJANGO_SETTINGS_MODULE=config.settings.prod`, `DJANGO_SECRET_KEY` **diferente** da real, `DATABASE_URL` da `opero_demo`, `DJANGO_ALLOWED_HOSTS=teste.opero.com.pt`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://teste.opero.com.pt`, `OPERO_BASE_DOMAIN=opero.com.pt` e `OPERO_DEMO_PASSWORD` (opcional; do cofre); (c) `migrate` com o `.env.demo` carregado; (d) `opero-demo.service` igual ao `opero.service` mas com `EnvironmentFile=.env.demo`, `--workers 2` e `--bind 127.0.0.1:8001`; (e) o Caddyfile com `handle @demo { reverse_proxy 127.0.0.1:8001 }` (matcher `host teste.opero.com.pt`) e um `handle { reverse_proxy 127.0.0.1:8000 }` para o resto, mais `caddy validate` e reinício; (f) `python manage.py repor_demo` com o `.env.demo` carregado e como o utilizador `opero`; (g) como repor mais tarde (o mesmo comando, depois `systemctl restart opero-demo`); (h) o aviso de que o `repor_demo` recusa qualquer base que não acabe em `_demo`.
- [ ] **Passo 4: escrever 8.2:** no admin da plataforma (`opero.com.pt/admin/`), criar o Grupo «Peco» com o endereço `peco` e as casas «Peco no Mercado» (`peco-no-mercado`) e «Peco no Foco» (`peco-no-foco`); mover a conta do TM para o grupo `peco` como Admin do grupo (como no passo 3 da secção 8); desativar o grupo `teste` da base real. **Sem dados, sem importar nada.**
- [ ] **Passo 5: secções 8 (último parágrafo), 9 e 11:** o parágrafo do grupo `teste` passa a dizer que a demonstração está em 8.1; a secção 9 acrescenta `sudo systemctl restart opero-demo` e o `migrate` com o `.env.demo`; a lista da secção 11 ganha «demonstração a responder em `teste.opero.com.pt`» e «`peco.opero.com.pt` mostra o ecrã de entrada». Marcar o que ainda não foi corrido como **[verificar]**.
- [ ] **Passo 6: entregar ao TM** com a Tarefa 2 (mesmo PR) ou à parte.

---

### Tarefa 4: pôr no ar e verificar (executa o TM, com o Claude a guiar)

Só depois de o PR das Tarefas 1 a 3 estar fundido na `main` e o CI verde. Os comandos estão em `docs/deploy.md` 8.1, 8.2 e 9; corrigir o ficheiro na hora quando um passo não bater certo (regra do próprio `deploy.md`).

- [ ] **Passo 1: atualizar o código na VPS** pela secção 9 (backup primeiro, `git checkout main`, `pip install`, `migrate`, `css`, `collectstatic`, reiniciar `opero`). É a **primeira** vez que a secção 9 corre: anotar o que não bater certo.
- [ ] **Passo 2: 8.1 (a) a (e):** base, `.env.demo`, `migrate`, serviço, Caddy. Verificar: `systemctl is-active opero-demo` → `active`; `curl -s -o /dev/null -w "%{http_code}\n" -H "Host: teste.opero.com.pt" -H "X-Forwarded-Proto: https" http://127.0.0.1:8001/` → `302` ou `200`; `sudo ss -ltnp | grep 8001` → só `127.0.0.1:8001`.
- [ ] **Passo 3: 8.1 (f):** `repor_demo` como `opero`; guardar no cofre a palavra-passe impressa (ou a de `OPERO_DEMO_PASSWORD`). Verificar: `psql -d opero_demo -tAc "select subdomain from core_organization"` → `teste`; o mesmo na base `opero` **não** tem a Tasca.
- [ ] **Passo 4: prova da recusa na base real** (ponto de atenção 1, em produção): com o `.env` real carregado, `python manage.py repor_demo` → `CommandError` com «_demo» e `select count(*) from core_organization` na `opero` igual ao de antes.
- [ ] **Passo 5: 8.2:** criar o grupo `peco` e as duas casas, mover a conta do TM, desativar o `teste` real. Verificar no browser: `https://peco.opero.com.pt/` mostra o ecrã de entrada e, depois de entrar, as duas casas sem dados; `https://teste.opero.com.pt/` entra com `gerente@tasca.pt` e a palavra-passe do cofre, e mostra stock, vendas, fichas e turnos; o sócio entra com as credenciais partilhadas à parte, não por este chat.
- [ ] **Passo 6: backups:** confirmar que a corrida das 04:30 só leva a base `opero` (o script não mudou) e que a `opero_demo` não aparece no Scaleway.
- [ ] **Passo 7: fechar o registo:** linha nova em `docs/historico/registo.md`, estado em `plan.md` (secção do deploy) e itens da secção 11 do `deploy.md` marcados. Entregar ao TM.

---

## Auto-revisão

- **Cobertura do desenho:** base nova (T3 a), serviço (T3 d), Caddy (T3 e), `repor_demo` e recusa (T2), endereço `teste` e palavra-passe (T1), Peco limpo (T3 8.2), documentação (T3), backups sem a demonstração (T4 passo 6), atualização nas duas instâncias (T3 passo 5, T4 passo 1). Fora do âmbito (temporizador, domínio próprio) ficou de fora.
- **Nomes:** `eh_base_de_demonstracao`, `repor_demo`, `--endereco`, `--password` e `OPERO_DEMO_PASSWORD` iguais em todas as tarefas.
- **Proporção:** o código novo é pequeno (duas opções e um comando de cerca de 30 linhas); o resto é ambiente e verificação.
