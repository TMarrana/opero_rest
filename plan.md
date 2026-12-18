# Opero Rest — Plano de Implementação do MVP

> Backoffice personalizado para restaurantes.
> Fonte: `docs/plano-mvp-clickup-backoffice-restaurantes.docx` (AT — produto; TM — desenvolvimento).
> Este documento é a tradução desse plano para engenharia. Decisões técnicas: TM.

---

## 0. Como usar este documento

**Este ficheiro é o estado do projeto, não só o plano.** Sempre que uma sessão de trabalho executa parte do plano, atualiza-o antes de terminar. É assim que a sessão seguinte — humana ou assistida — sabe onde pegar sem reler o código todo.

### Protocolo de atualização

Ao concluir qualquer trabalho de uma fase (a especificação está em `docs/fases.md`):

1. **Marcar as caixas** dos itens efetivamente concluídos e verificados, em `docs/fases.md`.
2. **Atualizar o estado** da fase no cabeçalho dela e em «Estado por fase», aqui em baixo.
3. **Acrescentar uma linha ao Registo de progresso** (secção 14) com a data, o que foi feito e o que ficou por fazer.
4. Se surgir um desvio ao plano — decisão diferente da prevista, ou dependência nova — **escrevê-lo no plano** em vez de o deixar só no código: nas Notas de desvio (`docs/historico/registo.md`) e na secção que ele muda.
5. **Mudar para o histórico** (`docs/historico/registo.md`) as linhas do registo para lá das 5 mais recentes.

### Convenção de marcação

| Marca | Significado |
|---|---|
| `- [ ]` | por fazer |
| `- [~]` | em curso ou parcial — explicar o que falta no Registo de progresso |
| `- [x]` | feito **e verificado** contra o critério de aceitação da fase |

**Só marcar `[x]` depois de verificar.** Uma caixa marcada é uma promessa à sessão seguinte de que aquilo funciona; código escrito mas não testado é `[~]`, não `[x]`.

### Estado por fase

| Fase | Estado |
|---|---|
| 0 — Fundação e sistema de design | ✅ Concluída |
| 1 — Stock, ponta a ponta | 🟡 Em curso |
| 2 — Pessoas | 🟡 Em curso |
| 3 — Vista do colaborador e PWA | 🟡 Em curso |
| 4 — Dashboard, estabilização e piloto | 🟡 Em curso |
| 5 — Ponto e ausências, segunda iteração | 🟡 Código completo; falta revisão visual, teste no telemóvel e aprovação do âmbito pela AT |
| 6 — Planeador de turnos | 🟡 Código completo; falta revisão visual do planeador e aprovação do âmbito pela AT |
| 7 — Quiosque e app do colaborador separados | 🟡 Código completo; âmbito aprovado pelo TM; falta testar num tablet e num telemóvel reais |
| 8 — Calendário mensal de ausências | 🟡 Código completo e visto no browser; falta a revisão do TM com dados reais |
| 9 — Vários restaurantes | 🟡 Código completo; o trabalhador em várias casas só foi testado pelos testes, não no browser. Âmbito aprovado pelo TM. Falta a confirmação do contabilista sobre a casa principal |
| 10 — Vendas a partir do SAF-T | 🟡 Código completo e visto no browser com dados sintéticos; falta validar com o ficheiro real do cliente de teste e ver as vendas por serviço no browser |
| 11 — Fornecedores e compras | 🟡 Código completo, testado e visto no browser; âmbito aprovado pelo TM; falta o uso real com um fornecedor |
| 12 — Consumos internos | 🟡 Código completo, testado e visto no browser; falta o consumo de pratos (Fase 13) e a resposta do contabilista sobre o mapa |
| 13 — Fichas técnicas | 🟡 Código completo, testado e visto no browser (só pelo texto das páginas); âmbito aprovado pelo TM; falta a revisão visual |
| 14 — Stock atualizado pelas vendas | 🟡 Código completo e testado; falta vê-la no browser e validá-la com dados reais. Desligada no piloto |
| 15 — Extração e análise de dados | 🟡 Código completo e testado (Análise com resumo, stock, pessoas e compras; exportação das listas). Falta decidir os agregados diários com o SAF-T real e rever no browser |

Legenda: ⬜ Por iniciar · 🟡 Em curso · ✅ Concluída

---

## 1. Contexto e objetivo

O MVP prova que o produto resolve um problema real num restaurante: **controlo básico e centralizado sobre pessoas, stock e operação diária**, sem depender de folhas de cálculo, cadernos ou ferramentas separadas.

No fim do MVP, um gerente consegue:

- entrar na aplicação com o seu utilizador;
- consultar e gerir trabalhadores;
- registar entrada e saída de trabalhadores;
- registar e aprovar pedidos de férias;
- criar artigos de stock e consultar stock atual e mínimo;
- registar entradas, saídas e ajustes de stock e consultar o histórico;
- dar acessos diferentes a gerente, responsável de stock e colaborador.

**Não é** um ERP, um POS nem software de contabilidade. Lê as vendas do POS a partir do ficheiro SAF-T (Fase 10), mas não fatura nem substitui o POS.

### Mapa do produto

As áreas que o produto tem de cobrir, e onde está cada uma neste plano (pedido do TM a 2026-10-26):

| Área | Onde está | Estado |
|---|---|---|
| Stock e movimentos | Fase 1 | 🟡 código feito; falta a revisão visual |
| Compras e fornecedores | Fase 11 (estava na V1.1) | 🟡 código feito |
| Trabalhadores, ponto e férias | Fases 2, 3, 5, 7 e 8; turnos na Fase 6 | 🟡 código feito; faltam os testes em aparelhos reais |
| Consumos internos | Fase 12 (estava na V1.1) | 🟡 código feito; os pratos esperam pela Fase 13 |
| Fichas técnicas | Fase 13 (estava no Futuro) | 🟡 código feito |
| Vendas do POS | Fase 10, pelo ficheiro SAF-T | 🟡 código feito; falta o ficheiro real |
| Atualização de stock por vendas | Fase 14 (estava no Futuro) | 🟡 código feito; desligado no piloto |
| Extração e análise de dados | exportação do mês na Fase 5; o resto na Fase 15 | 🟡 código feito; falta a revisão no browser |
| Vários restaurantes | Fase 9 | 🟡 código feito; falta ver no browser o trabalhador em várias casas |

### Posicionamento
Os HRIS generalistas, como a Factorial, ganham pela amplitude: payroll, recrutamento, avaliação de desempenho, marketplace de integrações. O Opero Rest não compete aí. Ganha pelo foco no restaurante: stock, ponto e turnos no mesmo sítio, ecrãs pensados para a cozinha e um registo de tempos que serve para a inspeção e para o contabilista sem configuração (estudo em `re-factorial/`, BR-007). Cada funcionalidade nova passa por este filtro: se só faz sentido para uma empresa de escritório, fica de fora.

### Desvio assumido face ao documento de origem

O docx trata a interface como mínima ("navegação simples", dashboard sem gráficos). Este plano eleva deliberadamente o nível de acabamento do frontend, por decisão do TM, porque os utilizadores finais mais frequentes são pessoal de cozinha e sala a usar telemóvel em serviço. Concretamente, acrescenta-se ao âmbito:

| Adição | Estado |
|---|---|
| Sistema de design próprio (secção 4) | Decidido |
| App do colaborador no telemóvel, separada do backoffice, só para consultar e pedir | Decidido |
| PWA instalável | Decidido |
| Ponto picado só no tablet partilhado, com nome e código (Fase 7) | Decidido pelo TM e confirmado a 2026-10-27. Falta dar conhecimento à AT (secção 7) |
| Fases 5 e 6: pausas, fecho do mês, saldo de férias, planeador de turnos | Decidido pelo TM a 2026-10-27: entram no piloto, ligadas. Falta dar conhecimento à AT (secção 12) |
| Fases 9 a 15: vários restaurantes, vendas pelo SAF-T, compras, consumos internos, fichas técnicas, stock pelas vendas, análise de dados | Pedido do TM. Decidido pelo TM a 2026-10-27: as Fases 9 a 13 entram no piloto, a 14 faz-se já e fica desligada no piloto (secção 12) |

Tudo o resto neste documento deriva do docx, exceto as Fases 5 e 6 e as Fases 9 a 15. As Fases 5 e 6 vêm do estudo da Factorial (`re-factorial/clone/prd.md`) e incluem duas coisas que o docx deixou fora do MVP: o saldo anual de férias e o planeamento visual de equipa. As Fases 9 a 15 trazem para o plano o que o docx deixava para a V1.1 ou para o futuro (secção 10).

---

## 2. Stack

| Camada | Escolha | Porquê |
|---|---|---|
| Runtime | Python 3.12 | já instalado no `.venv` |
| Framework | Django 5.x | auth, permissões, ORM, migrações e admin resolvidos de origem |
| Interatividade | HTMX + Alpine.js | ações parciais sem SPA; sem Node no sistema |
| CSS | Tailwind CSS **standalone** (`tools/tailwindcss.exe`) | binário único, lê `tailwind.config.js` sem npm |
| BD (dev) | SQLite | zero setup |
| BD (prod) | PostgreSQL | via `dj-database-url` e variável de ambiente |
| Config | `django-environ` | settings por ambiente, segredos fora do código |
| Estáticos (prod) | `whitenoise` | serve estáticos sem depender do proxy |
| Testes | `pytest-django`, `pytest-cov` | |
| Feriados | cálculo próprio em `vacations/holidays.py` *(Fase 5)* | feriados nacionais portugueses, incluindo os móveis (Sexta-feira Santa, Páscoa, Corpo de Deus); os municipais ficam em `vacations.Holiday` (ver Notas de desvio) |
| XML de fora | `defusedxml` *(Fase 10, instalado)* | o SAF-T vem de outro programa: lê-se em streaming e sem expandir entidades |
| Excel | `openpyxl` *(Fase 15)* | extração de dados em Excel, além do CSV |

### O que as Fases 5 e 6 não acrescentam

- **Sem fila de tarefas** (Celery, Redis, cron). O aviso de mês por fechar e o estado «por resolver» calculam-se quando se lê a página, não por um job agendado. Só as notificações push (P2) podem vir a precisar de um envio em segundo plano.
- **Sem SPA para o planeador.** A grelha semanal é feita com HTMX e Alpine: clicar numa célula e escolher o turno guardado. O arrastar e largar vem depois e, se vier, usa o SortableJS vendored em `static/js/`, sem npm.
- **Sem biblioteca de auditoria** (`django-simple-history`). O histórico de correções é um modelo próprio, porque só existe num sítio e precisa de motivo e autor obrigatórios.
- **Exportação com o módulo `csv` do Python.** O `openpyxl` entra na Fase 15, com a extração de dados em Excel.
- **Notificações push (P2):** `pywebpush` com chaves VAPID, sobre o service worker que já existe. Só depois do teste em iOS (BR-004).

### Cuidados

- **Hora local.** `TIME_ZONE = "Europe/Lisbon"` e `USE_TZ = True`. O `work_date` calcula-se na hora local da entrada, não em UTC, e na noite da mudança de hora um turno tem uma hora a mais ou a menos. Tem de haver um teste para isto.
- **SQLite não serve de prova de concorrência.** O SQLite ignora o `select_for_update()`, e as constraints de sobreposição de turnos (`ExclusionConstraint` com `btree_gist`) só existem em PostgreSQL. As regras ficam nos serviços, e os testes correm também contra PostgreSQL antes do piloto.
- **CSS compilado.** Depois de mexer em templates, corra `python manage.py css`, ou deixe `python manage.py css --watch` a correr noutro terminal. Com `DEBUG` ligado, o `manage.py check` avisa (`opero.W001`) quando o CSS fica para trás.

**HTMX e Alpine são vendored** em `static/js/`, não carregados de CDN: a PWA precisa de shell offline e a rede de um restaurante não é de confiança.

### Decisões estruturais

- **`AbstractUser` custom desde a primeira migração.** Trocar o modelo de utilizador depois de existirem dados é uma operação dolorosa. Faz-se no dia 1, mesmo que comece sem campos extra.
- **Permissões por Django Groups**, um por perfil, mais mixins de verificação explícita nas views. Não confiar apenas em esconder botões no template.
- **Multi-tenant preparado, não exposto.** Existe `core.Restaurant` e todos os modelos operacionais têm FK `restaurant` desde o início — acrescentar isto mais tarde obriga a migrar dados existentes. Mas o MVP serve **um restaurante por instância**: não há seletor de restaurante na UI nem middleware de tenant. O docx deixa em aberto se cada cliente terá domínio próprio, subdomínio ou área partilhada; esta abordagem não fecha nenhuma dessas portas.

  **A Fase 9 expõe-no:** várias casas por cliente, com a casa ativa em cada pedido (`core/middleware.py`). Os atalhos de casa única saíram: `restaurant_scope()` recebe o pedido e, sem casa ativa, não devolve nada, e já não há `Restaurant.objects.first()` nas views.

---

## 3. Estrutura de ficheiros

Revista a 2026-11-14, na arrumação pasta a pasta.

```
opero_rest/
  manage.py                 # runserver em 127.0.0.1:8001 por omissão
  requirements.txt          requirements-dev.txt     pytest.ini     ruff.toml
  .env.example              .gitignore               .gitattributes
  tailwind.config.js
  tools/tailwindcss.exe     # standalone, fora do git (python manage.py css)
  .github/workflows/ci.yml  # SQLite, PostgreSQL com migrações reais, e o build do CSS

  config/
    settings/{base,dev,prod}.py
    urls.py  wsgi.py        # wsgi em settings.prod por omissão

  core/                     # Organization (grupo), Restaurant (casa), WorkArea; middleware do grupo e da
                            # casa ativa; permissions.py (a matriz da secção 7) e mixins; utils (datas e ids
                            # do endereço), formatos (números à portuguesa), exports (CSV e Excel); config e
                            # casas do grupo; templatetags (ícones, gráficos SVG); comandos css e demo
  accounts/                 # User, Membership (perfil por casa), login, password provisória, dispositivo
  workers/                  # Worker, código de ponto, conta da app
  kiosk/                    # tablet partilhado: nome, código e marcação
  attendance/               # TimeEntry, pausas, correções, pedidos, fecho do mês (month.py), desvios
  vacations/                # VacationRequest, AbsenceType, Allowance, Holiday, BlockedPeriod; feriados nacionais
  shifts/                   # ShiftTemplate, Shift, RestDay, WeekPublication
  inventory/                # Category, Item, StockMovement, transferências, consumos internos, contagens
  sales/                    # SAF-T: saft.py lê, services.py grava, reports.py conta, stock.py abate;
                            # sintetico.py gera ficheiros de teste
  purchasing/               # Supplier, SupplierItem, PurchaseOrder, Receipt
  recipes/                  # Recipe, RecipeVersion, RecipeLine, RecipeProduct
  analytics/                # Análise (Fase 15): resumo, stock, compras e pessoas
  dashboard/                # painel da casa e painel do grupo
  staff/                    # app do colaborador (PWA)

  templates/
    base_manage.html  base_staff.html  base_kiosk.html  erro_base.html  403/404/500
    components/             badge, botao, campo, exportar, menu_acoes, modal, tabela, talao, toast
    manage/                 um diretório por módulo
    staff/  kiosk/  accounts/
    partials/               fragmentos de resposta HTMX

  static/
    src/input.css           # fonte Tailwind
    css/app.css             # gerado, fora do git
    js/                     # htmx.min.js, alpine.min.js, app.js (app), casa.js (backoffice)
    fonts/                  # Inter e Playfair Display
    manifest.webmanifest  sw.js  icons/  img/

  tests/                    # pytest; conftest.py com as fixtures, quiosque.py com ajudas

  docs/
    fases.md                # a especificação das Fases 0 a 15 (era a secção 8)
    historico/registo.md    # o registo de progresso antigo e as notas de desvio
    plano-mvp-clickup-backoffice-restaurantes.docx   # o plano de produto de origem
    superpowers/plans/      # planos de trabalho (revisão geral de 2026-11-07)
```

---

## 4. Direção de design

Fixada aqui para que a implementação não tome decisões visuais avulsas ecrã a ecrã.

**Desde 2026-10-27, a linguagem visual é a do shot «EMBER — Restaurant Dashboard» (Tajrin Nahar, Dribbble), por decisão do TM.** Substitui a direção «back of house» anterior (aço, carvão, mono), que rejeitava precisamente o creme, a serifa e a terracota. Do EMBER vem a linguagem: cores, tipografia, forma, cartão de perfil, navegação com contadores, estados em pílula, números com ícone tingido e seguimento por passos. Não vêm o nome, o logo, as fotografias nem os textos. O logo do Opero mantém-se, com uma variante de palavra escura para fundos claros (`static/img/logo-opero-escuro.png`).

### Paleta

As cores base estão em `static/src/input.css`. Os tons claros e escuros são **escalas fixas** em `tailwind.config.js` (`neutro-50…900`, `floresta-50…900`, e 50/100/200/700 de `chama`, `perigo`, `alerta`, `servico` e `ambar`). Sobre fundos claros não se usa transparência (`bg-x/10`), porque dá tons diferentes conforme o fundo; usa-se o tom da escala. A transparência fica para as sobreposições do cartão verde e dos fundos de modal.

| Token | Hex | Uso |
|---|---|---|
| `carvao` = `neutro-900` | `#221E18` | tinta: texto principal |
| `floresta` | `#15302B` | preenchimentos: botão primário, item ativo, cartão de perfil |
| `creme` | `#FAF6EB` | fundo das três superfícies; texto sobre `floresta` |
| `neutro-50…800` | `#FDFBF7` … `#36322B` | fundos de cabeçalhos de tabela, pílulas, bordas |
| `linha` | `#ECE5D9` | filetes e divisórias |
| `superficie` | `#FFFFFF` | cartões, tabelas, formulários |
| `chama` | `#C2461B` | **só** a ação principal da página e os contadores |
| `perigo` | `#B42318` | ações irreversíveis, erros, recusado |
| `alerta` | `#B54708` | avisos: stock baixo, registos por resolver, conflitos, linhas sem custo |
| `servico` | `#2E7D4F` | estado «em serviço», aprovado |
| `ambar` | `#E39B2D` | à espera, perfil no cartão verde |
| `ardosia` = `neutro-600` | `#6E675B` | texto secundário (5,2:1 sobre creme) |

Hierarquia de botões: **laranja** (`btn-acento`) só na ação principal da página, no cabeçalho, uma por ecrã; **verde** (`btn-primario`) para gravar e para a ação de cada cartão ou linha; **branco** (`btn-fantasma`) para o resto; **vermelho** (`btn-perigo`) para o que não se desfaz. Estados em pílula: tom 50 de fundo e tom 700 no texto (AA).

### Espaço, forma e elevação

- **Espaçamento:** interior dos cartões 24px (`p-6`), cabeçalho de cartão `px-6 py-4`, linhas de lista e de tabela com 56px, 24px do título ao conteúdo, 32px entre secções. Nas tabelas, 24px na primeira e na última coluna e 20px nas outras.
- **Raios:** três. 12px (`rounded-xl`) nos campos e blocos pequenos, 16px (`rounded-2xl`) nos cartões, modais e moldura, pílula (`rounded-full`) nos botões e estados.
- **Sombras:** três níveis em `tailwind.config.js`: `shadow-cartao` (repouso), `shadow-elevado` (cartão clicável ao passar o rato), `shadow-flutuante` (modais, painéis e menus).
- **Largura:** o conteúdo do backoffice vai até `max-w-7xl`; o calendário e o planeador usam a largura toda.

### Tipografia

Ficheiros variáveis servidos localmente a partir de `static/fonts/`, sem chamadas ao Google Fonts.

| Papel | Face | Onde |
|---|---|---|
| Display | **Playfair Display** (600–800) | **só** o título da página (`titulo-pagina`), os nomes no cartão verde, os títulos dos modais e do quiosque |
| Corpo | **Inter** (400–700) | tudo o resto: `secao-titulo` (18px semibold), `cartao-titulo` (16px semibold), botões |
| Dados | **Inter** com figuras tabulares (`font-dados`) | quantidades, horas, datas, valores; nunca partem de linha nas tabelas |

**Regra transversal: todos os números usam figuras tabulares**, para as colunas alinharem. Um total vazio mostra-se como `0h00`, não como «—».

### Componentes

Em `static/src/input.css` e `templates/components/`; a página `/componentes/` mostra-os todos. Os principais: `.cartao` (branco, 16px), `.cartao-perfil` (verde com o círculo no canto), `.nav-item` e `.contador`, `.separadores` (filtros e sub-navegação em pílula), `.mosaico` (ícone tingido), `.link-acao` (ação de uma linha), `.link-voltar` (migalha), `.aviso`. Ícones de traço em linha com `{% load interface %}{% icone "nome" %}` (`core/templatetags/interface.py`, desenhos do Lucide, ISC), e iniciais nos avatares com `|iniciais`.

### O histórico

O antigo «talão» continua a ser a forma do histórico: uma linha por movimento num cartão branco, com a hora em cima e o autor em baixo, que se acrescenta e nunca se apaga. Perdeu o bloco mono e o filete tracejado.

### Ergonomia

Alvos de toque ≥48px na app e no quiosque. Contraste AA no texto (verificado token a token). A borda dos campos (`neutro-300`) é clara e fica abaixo dos 3:1 do WCAG 1.4.11; o campo distingue-se pelo rótulo, pela sombra interior e pela borda escura ao passar e no foco. É uma troca assumida pelo TM a 2026-10-27. `prefers-reduced-motion` respeitado. Foco de teclado visível (anel verde). Abaixo de `lg`, a coluna do backoffice abre numa gaveta.

### Sala limpa
As funcionalidades inspiradas no estudo da Factorial reconstroem comportamentos e não copiam materiais: nem textos, nem nomes de ecrãs, nem ícones, nem cores. Os termos da Factorial proíbem a engenharia reversa (BR-003). Todo o microcopy é escrito de raiz em português, segundo a secção 9.

---

## 5. Três superfícies

São três produtos sobre o mesmo backend, não um produto com menus condicionais. Desde a Fase 7, **o ponto só se pica no tablet partilhado**, e a app do colaborador serve para consultar e pedir.

| | Quiosque | App do colaborador | Backoffice |
|---|---|---|---|
| Quem | todos os que têm ficha e código, incluindo gerentes e responsáveis de stock | todos os que têm conta | Admin, Gerente, Resp. stock |
| Onde | tablet do restaurante, ativado pelo gerente | telemóvel de cada um | computador ou tablet do gerente |
| Como se entra | nome e código, sem login | email e password, sessão longa | email e password |
| O que faz | entrada, pausa, saída | histórico, turnos, férias, saldo, correções | tudo o resto |
| Sem rede | avisa que nada foi registado | — | — |

### `base_kiosk.html` — quiosque (tablet partilhado)

Fundo creme, cartão verde com o nome, botões grandes, sem navegação. Três passos: **nome → código → ação**.

```
┌─────────────────────────────┐
│  Quem está a picar?         │
│  [Marta Silva] [Rui Gomes]  │   1. um botão por pessoa
│  [João Duarte] [Beatriz N.] │
└─────────────────────────────┘
┌─────────────────────────────┐
│  Marta Silva                │
│  ● ● ● ○                    │   2. teclado numérico no ecrã
│  [1][2][3] … [⌫][0][OK]     │
└─────────────────────────────┘
┌─────────────────────────────┐
│  Olá, Marta                 │
│  Em turno desde 11:58       │   3. só as ações possíveis no estado atual
│  [        SAÍDA        ]    │      fora de turno: ENTRADA (`servico`)
│  [Pausa · Refeição] [Curta] │      em turno: SAÍDA (`chama`) + pausas
└─────────────────────────────┘      em pausa: TERMINAR PAUSA (contorno `aco`)
```

- **Sem sessão.** O quiosque nunca faz login. O código confirma quem está a picar e devolve um token assinado, válido por 60 segundos, que só serve para essa marcação. Ninguém herda o lugar de quem picou antes, e um código nunca abre a app nem o backoffice.
- **Pausas sem passo extra.** Os tipos de pausa ativos aparecem como botões ao lado da Saída. Com um só tipo, o botão diz «Iniciar pausa».
- **Confirmação da entrada.** Fica visível até alguém tocar «OK», ou no máximo 15 segundos. Mostra a hora da entrada, a saída prevista pelo turno publicado do dia (ou «Sem turno previsto hoje»), e os esquecimentos: a saída anterior que esta entrada acabou de pôr de lado e quantos registos estão por resolver. Todos levam à mesma indicação: «Peça a correção na app», ou «Fale com o gerente para corrigir» a quem não tem conta.
- **Confirmação da saída e das pausas.** Informação mínima, o nome, a ação e a hora, durante 5 segundos ou até tocar «OK».
- **Entrada aberta há pouco.** Quando há uma entrada aberta que ainda não passou do limite, o ecrã de ações diz desde quando («Em turno desde 24/10 às 19:02»). Se já passou meia hora do fim do turno previsto (ou 10 horas, sem turno), avisa que provavelmente ficou uma saída por picar: pique a saída, depois a entrada, e peça a correção da hora.
- **Sem rede, nada fica registado,** e o ecrã diz isso claramente. Não há fila offline. O gerente acrescenta o registo depois, com motivo (registo manual da Fase 2).

### `base_staff.html` — app do colaborador

Mobile-first, fundo creme, coluna única, cartão verde com o estado do dia no topo. **Não tem botão de ponto.** O ecrã inicial mostra o estado do dia, só para leitura (em turno desde, em pausa, fora de turno, turno previsto de hoje), os totais do dia e da semana, os avisos de registos por resolver com ligação para o pedido de correção, e três entradas: Turnos, Histórico (onde se pedem as correções) e Férias.

```
┌───────────────────┐
│  Olá, Marta       │
│  09:14 · Terça    │
│                   │
│  Em turno · 08:58 │   estado do dia, só leitura
│  Turno 09–16 Sala │
│                   │
│  Hoje     5h16    │   mono, tabular
│  Semana   32h10   │
│                   │
│  [Turnos]         │
│  [Histórico]      │
│  [Férias]         │
└───────────────────┘
```

Entra-se com email e password. A sessão dura o defeito do Django (14 dias), por isso a password raramente se escreve. A conta é criada pelo admin ou pelo gerente com uma password provisória, que o colaborador muda no primeiro login (secção 7). Continua a ser uma PWA instalável (`start_url` `/equipa/`), e o service worker guarda só a casca e as últimas páginas vistas.

### `base_manage.html` — backoffice

Desktop-first, funcional em tablet. A aplicação numa folha creme sobre fundo areia, com cabeçalho (logo, casa, conta) e uma coluna à esquerda: o cartão de perfil e o cartão de navegação, com contadores do que está por tratar. A entrada Férias abre o calendário mensal da Fase 8. As áreas do docx:

`Dashboard · Trabalhadores · Ponto · Férias · Stock · Configuração`

Depois do MVP juntaram-se Grupo (Fase 9, só o Admin do grupo), Turnos (Fase 6), Compras (Fase 11, com o stock) e Vendas (Fase 10, Admin e Gerente).

Conteúdo denso, tabelas com pesquisa e filtros, figuras mono alinhadas à direita, histórico sempre a um clique de distância de qualquer ação que altere stock, ponto ou férias.

---

## 6. Modelo de dados

### `core`

**`Restaurant`** — `name`, `slug`, `is_active`, timestamps.
**`TimeStampedModel`** (abstract) — `created_at`, `updated_at`. Base de tudo o resto.

### `accounts`

**`User(AbstractUser)`** — `email` como `USERNAME_FIELD`, `restaurant` (FK), `role` (choices: `ADMIN`, `MANAGER`, `STOCK`, `STAFF`), `must_change_password` *(Fase 7)*. Até à Fase 7 guardava também o PIN (`staff_pin`, `pin_set_at`), que passou para o `Worker`.

### `workers`

**`Worker`** — `restaurant` (FK, a casa principal), `other_restaurants` (M2M, as outras casas do grupo onde pica e tem turnos, *Fase 9*), `full_name`, `contact`, `job_title`, `is_active`, `user` (OneToOne, nullable), `start_date` (nullable), `notes`, `kiosk_code` (hash, nullable) e `code_set_at` *(Fase 7)*.

O código de ponto pertence à ficha e não à conta: quem não tem email pica no tablet na mesma, só não tem app. Ter conta é opcional; para picar, é preciso ter código.

Sem documentos laborais, contratos, recibos ou cálculo salarial — excluídos pelo docx.

### `inventory`

**`Category`** — `restaurant` (FK), `name`. Sementes: bebidas, mercearia, frescos, limpeza, embalagem.

**`Item`** — `restaurant` (FK), `name`, `category` (FK), `unit` (choices: `UN`, `KG`, `L`, `CX`, `EMB`), `current_stock` (Decimal 12,3), `minimum_stock` (Decimal 12,3), `reference_cost` (Decimal, nullable), `is_active`, `notes`.

**`StockMovement`** — `item` (FK), `movement_type` (`ENTRADA`, `SAIDA`, `AJUSTE_POS`, `AJUSTE_NEG`), `quantity` (Decimal, sempre positiva), `occurred_at`, `created_by` (FK User), `reason`, `reference` (nullable).

| Tipo | Quando | Efeito |
|---|---|---|
| Entrada | receção de mercadoria, compra, devolução | aumenta |
| Saída | consumo manual, quebra, desperdício | diminui |
| Ajuste positivo | contagem física superior ao registado | aumenta |
| Ajuste negativo | contagem física inferior ao registado | diminui |

Fora do MVP, por decisão do docx: lotes, datas de validade, múltiplos armazéns, conversão de unidades, preço médio ponderado, fichas técnicas.

### `attendance`

**`TimeEntry`** — `worker` (FK), `check_in`, `check_out` (nullable), `corrected_by` (FK User, nullable), `correction_reason`, `corrected_at`.

### `vacations`

**`VacationRequest`** — `worker` (FK), `start_date`, `end_date`, `status` (`PENDENTE`, `APROVADO`, `RECUSADO`, `CANCELADO`), `request_note`, `decided_by` (FK User, nullable), `decided_at`, `decision_note`.

Fora do MVP: contagem automática de saldo anual, integração com payroll, regras laborais, substituições, planeamento visual de equipa. As Fases 5 e 6 trazem o saldo anual e o planeamento para o piloto (decidido pelo TM a 2026-10-27), e as alterações ao modelo de dados estão descritas nessas fases.

### Depois do MVP

As Fases 9 a 15 acrescentam o grupo e o acesso por casa (`core.Organization`, `accounts.Membership`), as vendas (app `sales`), as compras (app `purchasing`), os consumos internos (em `inventory`) e as fichas técnicas (app `recipes`). Os modelos estão descritos em cada fase. A invariante 1 mantém-se: compras, consumos, transferências e vendas mexem no stock só através do `register_movement()`.

### Invariantes — implementar e testar

Estas regras são o núcleo do sistema. Cada uma tem um teste dedicado na secção 11.

1. **O stock nunca é editado diretamente no artigo.** `Item.current_stock` só muda através de um `StockMovement`, num serviço `inventory/services.py::register_movement()` dentro de `transaction.atomic()` com `select_for_update()` sobre o item. Nenhuma view escreve `current_stock`.
2. **Movimentos não se apagam.** Sem delete na UI nem no admin. Correções fazem-se com novos movimentos de ajuste, preservando o histórico.
3. **Um trabalhador não pode ter dois turnos abertos.** `UniqueConstraint` parcial (`worker`, `check_out__isnull=True`) mais validação no serviço.
4. **Não há saída sem entrada prévia.** Marcar saída sem turno aberto é rejeitado com mensagem clara.
5. **Cada registo guarda data, hora e utilizador.** Ponto, movimentos e decisões de férias.
6. **Pedidos de férias aprovados não se apagam.** E o sistema avisa visualmente quando um pedido se sobrepõe a outro já aprovado do mesmo trabalhador. Um pedido já decidido não volta a ser decidido (`decide_request()` só aceita pedidos pendentes): se um pedido foi recusado, o colaborador faz um pedido novo.
7. **Uma correção nunca apaga o valor anterior.** O histórico de correções (`attendance.EntryCorrection`) guarda o antes e o depois, com autor, motivo e data. *(Fase 5)*
8. **Um mês aprovado não muda** sem que seja reaberto de forma explícita e auditada. *(Fase 5)*
9. **Um registo por resolver não conta para os totais.** *(Fase 5)*

10. **O colaborador nunca vê um turno em rascunho nem um turno em reserva.** *(Fase 6)*

---

## 7. Perfis, permissões e autenticação

### Matriz de acesso

| Ação | Admin | Gerente | Resp. stock | Colaborador |
|---|:--:|:--:|:--:|:--:|
| Criar utilizadores, atribuir perfis | ✓ | | | |
| Criar contas da app e repor a password, para Colaborador e Resp. stock *(Fase 7)* | ✓ | ✓ | | |
| Definir e repor o código de ponto *(Fase 7)* | ✓ | ✓ | | |
| Configurações do restaurante | ✓ | | | |
| Gerir trabalhadores | ✓ | ✓ | | |
| Consultar ponto da equipa | ✓ | ✓ | | |
| Corrigir registo de ponto (auditado) | ✓ | ✓ | | |
| Aprovar / recusar férias | ✓ | ✓ | | |
| Criar e editar artigos | ✓ | ✓ | ✓ | |
| Registar movimentos de stock | ✓ | ✓ | ✓ | |
| Consultar stock, alertas e histórico | ✓ | ✓ | ✓ | |
| Marcar o próprio ponto (só no tablet, desde a Fase 7) | ✓ | ✓ | ✓ | ✓ |
| Ver o próprio histórico | ✓ | ✓ | ✓ | ✓ |
| Submeter pedido de férias | ✓ | ✓ | ✓ | ✓ |
| *Fases 5 e 6* | | | | |
| Configurar áreas, tipos de pausa e de ausência, feriados, períodos bloqueados | ✓ | | | |
| Pedir correção do próprio registo | ✓ | ✓ | ✓ | ✓ |
| Decidir pedidos de correção, aprovar e reabrir o mês, exportar | ✓ | ✓ | | |
| Registar ausência em nome de um trabalhador (fica aprovada) | ✓ | ✓ | | |
| Planear e publicar turnos | ✓ | ✓ | | |
| Ver os próprios turnos publicados | ✓ | ✓ | ✓ | ✓ |
| *Fases 9 a 15* | | | | |
| Criar e editar casas, dar e tirar acessos, painel do grupo | só o Admin do grupo | | | |
| Transferir stock entre casas | ✓ | ✓ | ✓ | |
| Importar o SAF-T e ver as vendas | ✓ | ✓ | | |
| Fornecedores, encomendas e receções | ✓ | ✓ | ✓ | |
| Registar consumos internos | ✓ | ✓ | ✓ | |
| Ver os próprios consumos | ✓ | ✓ | ✓ | ✓ |
| Criar e editar fichas técnicas | ✓ | ✓ | ✓ | |
| Relatórios e extração de stock e compras | ✓ | ✓ | ✓ | |
| Relatórios e extração de vendas e de pessoas | ✓ | ✓ | | |

Na Fase 9, o perfil passa a ser por casa: a mesma pessoa pode ser gerente numa casa e não ter acesso a outra. Acima dos quatro perfis fica o **Admin do grupo**, que vê e configura todas as casas do mesmo cliente e é o único a ver as casas lado a lado.

Regras que decorrem do docx:

- O colaborador não vê férias, horários nem consumos de outros colaboradores.
- O colaborador não edita artigos nem altera stock.
- O responsável de stock não gere permissões de utilizadores.
- Nenhum utilizador comum apaga movimentos de stock.
- O número de administradores deve ser reduzido.

Regra do estudo da Factorial: os perfis continuam fixos. Não há grupos de permissões configuráveis nem interruptores por funcionalidade, porque num restaurante quem decide é o gerente e um único nível de aprovação chega (secção 10, «Não fazer»).

**Decidido pelo TM a 2026-10-27** (a dúvida vinha do próprio docx): o gerente também pode criar artigos, registar movimentos e tratar das compras, como o responsável de stock. Num restaurante pequeno é muitas vezes ele quem recebe a mercadoria e acerta o stock. Falta a AT tomar conhecimento. É mais permissivo, e restringir depois é uma linha de código; alargar depois obriga a repensar fluxos.

### Autenticação e código de ponto (desde a Fase 7)

| Caminho | Quem | Dá acesso a |
|---|---|---|
| Email + password | Admin, Gerente, Resp. stock | backoffice, e a própria app |
| Email + password | Colaborador | **apenas** a app do colaborador |
| Nome + código no tablet | qualquer trabalhador com código | **apenas** uma marcação; não cria sessão |

Fronteira de segurança explícita: **um código de ponto nunca abre uma sessão**, nem na app nem no backoffice, mesmo que o titular seja gerente. O quiosque não faz login: o código serve para uma marcação e mais nada.

**Código de ponto.** De 4 a 6 algarismos, guardado no `Worker` com o hasher de passwords do Django. É definido e reposto pelo gerente. Ao fim de 5 falhas seguidas, o código desse trabalhador fica bloqueado durante 60 segundos. O ecrã de nomes só abre num navegador ativado pelo gerente como dispositivo do restaurante (cookie assinado, 180 dias, com a área de trabalho). Já não há o modo «telemóvel pessoal»: um cookie antigo desse modo deixa de dar acesso ao quiosque.

**Contas da app.** São criadas pelo admin ou pelo gerente a partir da ficha do trabalhador. O sistema gera uma password provisória, que só se mostra uma vez, e o colaborador é obrigado a mudá-la no primeiro login (`must_change_password`). Esquecer a password resolve-se da mesma maneira: o gerente gera uma nova provisória. Não há recuperação por email, porque o envio de emails ainda não está configurado (secção 12).

O gerente só cria e gere contas com os perfis Colaborador e Responsável de stock. Contas de Gerente e de Admin só o admin as gere, porque o número de administradores deve ser reduzido. Ninguém muda o próprio perfil nem repõe a própria password neste ecrã.

**Decidido pelo TM, confirmado a 2026-10-27; falta a AT tomar conhecimento.** O docx exclui geolocalização, QR code, biometria e relógio físico, mas não se pronuncia sobre um código de marcação. Racional: obrigar pessoal de cozinha a escrever email e password em serviço torna o registo de ponto inutilizável. Picar só no tablet do restaurante dá credibilidade ao registo, porque ninguém marca a entrada a caminho do trabalho, e o código só dá acesso a uma marcação.

---

## 8. Fases de implementação

A especificação de cada fase (0 a 15), com as caixas e os critérios de aceitação, está em [`docs/fases.md`](docs/fases.md). O estado de cada uma está na secção 0, em «Estado por fase».
Ao fechar trabalho de uma fase, as caixas marcam-se lá e o estado muda aqui.

---

## 9. Estados e feedback

Regra transversal, aplicada em todos os ecrãs das três superfícies.

- **Toast de confirmação** em todas as ações de escrita, com o mesmo verbo do botão que a despoletou: "Registar entrada" → "Entrada registada".
- **Indicador de loading** (`hx-indicator`) em todas as ações HTMX; botão desativado durante o pedido, para eliminar duplos submits.
- **Ecrãs vazios com instrução e a ação seguinte.** Nunca "sem dados": "Ainda não há artigos. Comece por criar o primeiro."
- **Erros em português simples**, que dizem o que falhou e como resolver. Não pedem desculpa, não são vagos.
- **Confirmação explícita** antes de ações irreversíveis: ajuste de stock, recusa de férias, correção de ponto.
- Uma ação principal clara por ecrã. Formulários curtos. Listagens sempre com pesquisa.
- **Quando uma ação é recusada por haver coisas por resolver, a mensagem diz quantas são e leva até elas.** Por exemplo, «Faltam 3 registos de 2 trabalhadores» com uma ligação para a lista. Aplica-se ao fecho do mês e à publicação de turnos com conflitos.
- **Estados de espera visíveis:** «pendente» nos pedidos, «rascunho» nos turnos. Uma coisa que ainda não teve efeito nunca parece feita.
- **Uma marcação que falhou nunca parece feita.** No quiosque, sem rede ou com erro do servidor, o ecrã diz «Nada foi registado» e o que fazer a seguir (Fase 7).

---

## 10. Fora do âmbito

### V1.1 — só depois do MVP estável num cliente piloto
A V1.1 passou para as Fases 11 (fornecedores, lista de compras, encomendas e receção), 12 (consumos internos) e 15 (relatórios básicos). Continuam a vir depois do piloto.

### Futuro
A leitura das vendas do POS (pelo SAF-T), a atualização de stock por vendas, as fichas técnicas e os vários restaurantes com painel de grupo passaram para as Fases 9, 10, 13 e 14. Ficam no futuro:
- **Ligação direta à API do POS**, em vez do SAF-T, para ter as vendas em tempo real. Só depois de a Fase 10 estar em uso e com a documentação na mão.
  - A Zone Soft tem uma «API Zone Soft» sobre os dados do ZS bms na nuvem, mas sem documentação pública.
  - O acesso faz-se pela Zone Soft ou pelo revendedor (estudo de 2026-10-25).
  - Cada POS é uma integração à parte.
- Previsão de compras.
- Aplicação móvel nativa.
- Integrações contabilísticas.
- Alertas por email, SMS ou WhatsApp.
- Gestão de validade e lotes.
- Relatórios financeiros avançados.
- Alergénios e informação nutricional nas fichas técnicas.

**Nada desta lista entra no MVP.** Construir agora põe em risco o prazo e a qualidade da primeira versão.

### Depois das Fases 5 e 6 (estudo da Factorial, prioridades P2 e P3)
- **P2:** trocas de turno entre colegas (precisam de notificações push na PWA; testar em iOS primeiro), uma caixa de pedidos única no dashboard (férias, correções e trocas), horas extra com um só nível de aprovação, cobertura mínima por área e hora, e horários fixos para quem não faz turnos.
- **P3:** geolocalização na marcação, só em modo de alerta e só depois de uma avaliação de impacto (AIPD), e equipas e contratos para grupos com várias casas (as casas em si entram na Fase 9). Na geolocalização guardam-se as coordenadas só no momento da entrada e da saída, nunca o percurso (BR-002). Turnos rotativos, com um padrão semanal ou quinzenal que se repete (R-036), entram quando houver um piloto com folgas rotativas fixas.
- **Integrações de payroll** (Primavera, Sage) e terminais de ponto: só depois de a exportação mensal estar em uso, e se o contabilista do piloto o pedir. Cada uma obriga a um programa de parceiros com meses de espera (BR-005).

### Não fazer
- **Biometria:** nem reconhecimento facial nem outros dados biométricos. A Lei 58/2019, art. 28, só permite tratá-los para assiduidade e controlo de acessos, e o código de ponto já resolve a marcação.
- **Contadores de férias:** nem vários países, nem proporcionalidade, nem escalões, nem saldos negativos transitados.
- **Aprovação em vários níveis.**
- **Grupos de permissões configuráveis:** os quatro perfis da secção 7 chegam.
- **Planeamento automático e arredondamento por tolerância.**
- **API pública e marketplace.**
- **Certificações** ISO 27001 e SOC 2 no MVP (BR-006).

---

## 11. Verificação

### Automática

```
python manage.py check
python manage.py makemigrations --check --dry-run
pytest
```

Um teste por invariante, no mínimo:

| Teste | Verifica |
|---|---|
| `test_stock_only_changes_via_movement` | o serviço atualiza corretamente; nenhuma view escreve `current_stock` |
| `test_movement_cannot_be_deleted` | não existe caminho de delete na UI nem no admin |
| `test_double_open_shift_rejected` | constraint e validação do turno aberto único |
| `test_checkout_without_checkin_rejected` | saída sem entrada devolve erro |
| `test_staff_cannot_see_others_data` | colaborador não acede a ponto nem férias de terceiros |
| `test_staff_cannot_edit_items` | colaborador recebe 403 nas views de stock |
| `test_kiosk_code_never_opens_a_session` | depois de picar com código, quem está no tablet continua anónimo: nem app nem backoffice *(Fase 7; substitui `test_pin_does_not_open_backoffice`)* |
| `test_vacation_overlap_flagged` | sobreposição com pedido aprovado é assinalada |

Testes da Fase 7, que substituem os da sessão PIN e da fila offline da Fase 3:

| Teste | Verifica |
|---|---|
| `test_next_person_does_not_inherit_previous` | duas pessoas seguidas no tablet: a segunda não herda nada da primeira |
| `test_action_token_expires` | um token de marcação com mais de 60 segundos, ou de outra pessoa, é recusado |
| `test_entry_confirmation_shows_planned_exit_and_forgotten_exit` | a confirmação da entrada mostra a saída prevista e a saída esquecida |
| `test_staff_app_has_no_mark_button` | a app do colaborador não tem botão de ponto e não aceita marcações |
| `test_manager_cannot_manage_manager_accounts` | o gerente só cria e gere contas de Colaborador e Resp. stock |
| `test_temporary_password_must_be_changed` | uma conta com password provisória só chega ao ecrã de mudar a password |

Testes da Fase 8, em `tests/test_calendario_ferias.py`:

| Teste | Verifica |
|---|---|
| `test_mostra_o_mes_com_aprovadas_e_pendentes` | o mês, as marcas aprovadas e pendentes e a contagem de quem está fora |
| `test_gerente_marca_ausencia_aprovada` | uma ausência marcada no calendário nasce aprovada, com o gerente como decisor |
| `test_gerente_cancela_ausencia_que_ainda_nao_acabou` | cancelar não apaga, guarda quem e quando, e tira a ausência do calendário |
| `test_ausencia_que_ja_acabou_nao_se_cancela` | uma ausência passada fica como está |

Quando as Fases 5 e 6 arrancarem, juntam-se estes testes. A lista completa de testes do estudo, um por regra, está em `re-factorial/clone/parity.md`.

| Teste | Verifica |
|---|---|
| `test_overnight_shift_counts_on_work_date` | um turno das 19h às 2h conta todo no dia da entrada, nas duas superfícies |
| `test_unpaid_break_excluded_from_total` | as pausas não pagas não contam para os totais |
| `test_correction_keeps_previous_values` | uma correção guarda o antes e o depois (invariante 7) |
| `test_approved_month_is_locked` | um mês aprovado recusa correções e registos manuais (invariante 8) |
| `test_unresolved_entry_excluded_from_total` | um registo por resolver não conta para os totais (invariante 9) |
| `test_blocked_period_rejects_request` | um pedido de férias num período bloqueado é recusado |
| `test_days_taken_skips_holidays` | o cálculo de dias não conta feriados nem folgas |
| `test_break_requires_open_entry` | não se inicia uma pausa sem entrada marcada |
| `test_manager_created_absence_is_approved` | uma ausência registada pelo gerente nasce aprovada |
| `test_staff_cannot_cancel_past_absence` | o colaborador cancela pedidos pendentes ou futuros, não passados |
| `test_balance_deducted_only_on_approval` | o saldo só desce quando o pedido é aprovado |
| `test_month_approval_lists_unresolved` | aprovar um mês com registos por resolver é recusado com a contagem |
| `test_staff_never_sees_draft_shift` | um turno em rascunho ou em reserva não aparece na vista staff (invariante 10) |
| `test_conflicts_block_publish` | sobreposição, ausência aprovada ou descanso insuficiente impedem a publicação |
| `test_approved_absence_moves_shift_to_backup` | uma ausência de dia inteiro aprovada passa o turno a reserva |
| `test_rest_day_not_deducted` | uma folga não desconta dias de férias |
| `test_work_date_across_dst_change` | um turno na noite da mudança de hora conta no dia certo e com a duração real |

Quando as Fases 9 a 15 arrancarem, juntam-se estes:

| Teste | Verifica |
|---|---|
| `test_no_cross_restaurant_leak` | em cada lista e cada detalhe, um objeto de outra casa dá 404, mesmo com o pk certo *(Fase 9, feito; ver `tests/test_varias_casas.py`)* |
| `test_post_from_other_restaurant_tab_rejected` | um formulário aberto noutra casa é recusado depois de mudar de casa *(Fase 9)* |
| `test_kiosk_shows_only_its_restaurant` | o tablet de uma casa só mostra a equipa dessa casa *(Fase 9)* |
| `test_transfer_moves_stock_between_restaurants` | a transferência tira de uma casa e põe na outra, na mesma transação *(Fase 9)* |
| `test_saft_wrong_nif_rejected` | um SAF-T de outro NIF é recusado sem gravar nada *(Fase 10, feito; ver `tests/test_vendas.py`)* |
| `test_saft_reimport_is_idempotent` | importar o mesmo ficheiro duas vezes não duplica documentos *(Fase 10, feito; ver `tests/test_vendas.py`)* |
| `test_saft_cancelled_and_credit_notes` | os anulados não contam e as notas de crédito abatem *(Fase 10, feito; ver `tests/test_vendas.py`)* |
| `test_saft_working_documents_ignored` | as consultas de mesa não contam como vendas *(Fase 10, feito; ver `tests/test_vendas.py`)* |
| `test_saft_keeps_no_customer_data` | nenhum dado do cliente final fica gravado *(Fase 10, feito; ver `tests/test_vendas.py`)* |
| `test_saft_entity_expansion_rejected` | um XML com entidades é recusado *(Fase 10, feito; ver `tests/test_vendas.py`)* |
| `test_sale_after_midnight_counts_on_service_day` | uma venda à 1h conta no dia de serviço anterior *(Fase 10, feito; ver `tests/test_vendas.py`)* |
| `test_receipt_creates_entry_movement` | a receção gera entradas com a referência da encomenda e atualiza o custo *(Fase 11, feito; ver `tests/test_compras.py`)* |
| `test_staff_sees_only_own_consumption` | o colaborador vê os seus consumos e não os dos outros *(Fase 12, feito; ver `tests/test_consumos.py`)* |
| `test_recipe_version_used_for_past_day` | o consumo de um dia passado usa a versão da ficha desse dia *(Fase 13, feito; ver `tests/test_fichas.py`)* |
| `test_sales_deduct_stock_once_per_day` | um dia de vendas gera um movimento por artigo, e reimportar não repete *(Fase 14)* |
| `test_credit_note_after_apply_returns_stock` | uma nota de crédito importada depois devolve o stock com um movimento novo *(Fase 14)* |
| `test_export_totals_match_screens` | os totais da exportação são os mesmos do ecrã *(Fase 15)* |

### Manual, por fase

Seguir os critérios de aceitação de cada fase (`docs/fases.md`), que são os do docx.

### Antes do piloto

- App do colaborador testada a 375px de largura **e num telemóvel real**, não só no emulador.
- Quiosque testado num tablet real, ao alto e deitado: nome, código e ação em menos de 5 segundos.
- Instalação da PWA verificada em Android e iOS.
- Percurso completo dos quatro perfis com as fixtures de demonstração.
- Build do Tailwind a correr em produção sem watch, com `--minify`.
- `collectstatic`, HTTPS, backups e restauro de backup testado uma vez.
- `pytest` a correr também contra PostgreSQL, para que os locks e as constraints sejam testados de verdade.
- Marcação num tablet partilhado por dois colaboradores seguidos: o segundo não herda nada do primeiro.
- Tablet sem rede: o ecrã diz que nada foi registado, e o gerente acrescenta o registo depois.
- Resposta da validação jurídica do registo de tempos (secção 12) arquivada e refletida nas regras.

---

## 12. Decisões em aberto

Bloqueiam a Fase 4, não a Fase 0. O desenvolvimento começa sem elas.

| Decisão | Quem | Impacto técnico |
|---|---|---|
| Nome final da marca e domínio | AT | **Nome decidido pelo TM a 2026-10-27: Opero**, como já está no logo, nos títulos e no manifest. O domínio escolhe-se com o hosting e entra no `ALLOWED_HOSTS` de produção. Falta a AT tomar conhecimento |
| Hosting e ambiente de produção | TM | **Decidido pelo TM a 2026-12-16: VPS na UE com Caddy, gunicorn e PostgreSQL 16 na mesma máquina**, `pg_dump` diário cifrado, snapshots, monitor de disponibilidade e Sentry. **Fornecedor: Hetzner, tipo CPX22 (Regular Performance, 2 vCPU, 4 GB, 80 GB, cerca de 20 €/mês), numa VPS nova só para o Opero** (a linha Cost-Optimized estava esgotada; o CPX12 de 2 GB e 1 vCPU ficou de fora por aperto de CPU) (o TM já tem conta Hetzner e outra VPS de outro projeto, que não se reutiliza por isolamento de dados). **Backups em Scaleway Object Storage** (França, S3, conta separada da Hetzner, regra de 30 dias no bucket). Uma PaaS europeia fica como saída se a operação pesar. **Primeiro deploy feito a 2026-12-16 e 2026-12-17** seguindo o `docs/deploy.md`, que foi corrigido com o que não bateu certo: `https://opero.com.pt` e `https://<endereço>.opero.com.pt` no ar com certificado wildcard (Caddy com o módulo do Cloudflare), o grupo `teste` criado e a entrada confirmada. Falta o monitor de disponibilidade, o Sentry e o grupo real do Peco |
| Isolamento por cliente: domínio, subdomínio ou área partilhada | AT + TM | **Decidido pelo TM a 2026-10-27: subdomínio por grupo desde o piloto** (`<endereço>.opero.com.pt`), com a mesma base de dados por baixo. Feito: `Organization.subdomain`, `OPERO_BASE_DOMAIN`, `OrganizationHostMiddleware`, `GroupHostBackend`. Fica antes do piloto porque mudar o endereço depois obrigava a ativar de novo os tablets e a instalar de novo a PWA em cada cliente. Pede DNS wildcard e certificado `*.opero.com.pt` no hosting. Falta a AT tomar conhecimento |
| Domínio e modelo de acesso | TM | **2026-12-16:** o `opero.pt` já está registado por terceiros (NS em `host-redirect.com`, SOA de abril de 2026). **Escolhido pelo TM: `opero.com.pt`, a registar na PTServidor** (cerca de 14,63 € + IVA por ano, renovação igual; sem delegação no DNS a 2026-12-16; falta registar, com NIF do titular, e passar os nameservers para o Cloudflare, para o certificado wildcard por desafio DNS). **Mantém-se um subdomínio por empresa** (`<endereço>.opero.com.pt`), em vez de uma entrada global: cada empresa tem o seu endereço, que mais tarde pode passar a ser a landing page do próprio cliente. O código não muda para o piloto; `OPERO_BASE_DOMAIN` e os textos que diziam `opero.pt` passaram a `opero.com.pt` (feito a 2026-12-16, com a delegação ao Cloudflare confirmada pelo DNS). Fica para depois do piloto: página pública por empresa na raiz do subdomínio (hoje a raiz leva ao login) e domínio próprio do cliente (certificado a pedido no Caddy). Regra: cada cliente fica no endereço que escolher, porque o tablet ativado e a PWA instalada ficam presos à origem |
| RGPD e tratamento de dados de trabalhadores | AT | retenção, exportação, consentimento, política de privacidade; DPA com o restaurante e lista de subcontratantes (BR-006) |
| Política de backups e recuperação | TM | **Decidido pelo TM a 2026-12-16 e feito a 2026-12-17:** `pg_dump` diário às 04:30 UTC, cifrado com **age** (chave pública na VPS, chave privada só no cofre), 7 dias na VPS e 30 dias no Scaleway Object Storage (bucket privado, regra de ciclo de vida de 30 dias, chave de acesso sem permissão de apagar), temporizador systemd. **Restauro testado a 2026-12-17** (secção 7.4 do `docs/deploy.md`). Falta: ver a primeira corrida automática, um alarme se o backup falhar, e repetir o restauro com dados reais |
| Permissões do gerente sobre stock (secção 7) | AT | **Decidido pelo TM a 2026-10-27: pode**, como estava: artigos, movimentos e compras. Restringir depois é uma linha nos mixins. Falta a AT tomar conhecimento |
| Código de ponto só no tablet partilhado (secção 7) | AT | **Confirmado pelo TM a 2026-10-27:** fica como está construído na Fase 7. A validação jurídica do registo de tempos pode ainda pedir mais. Falta a AT tomar conhecimento |
| Cliente piloto e disponibilidade semanal AT/TM | AT | **Decidido a 2026-10-27: o piloto é a Peco**, o mesmo cliente de teste (POS Zone Soft), com duas casas: Peco no Mercado e Peco no Foco. O endereço será `peco.opero.com.pt`. Não há calendário fixo de reuniões: a AT e o TM estão em contacto constante |
| Âmbito das Fases 5 e 6 (saldo anual e planeamento, que o docx exclui do MVP) | AT | **Decidido pelo TM a 2026-10-27:** as duas entram no piloto e ficam ligadas. Os valores por omissão (14 h por resolver, 22 dias de férias, 11 h de descanso, formato do CSV) continuam à espera do contabilista e do jurista. Falta a AT tomar conhecimento |
| Validação jurídica do registo de tempos, férias e descansos (Código do Trabalho; Q-001 e Q-010 do estudo) | AT, com contabilista ou jurista | pode bloquear o piloto; define os valores por defeito da Fase 5 |
| Formato da exportação mensal | AT, com o contabilista | formato do ficheiro na Fase 5 |
| Contrato coletivo da restauração (Q-010) e dias de férias extra (Q-008) | AT, com contabilista | turnos, folgas, trabalho noturno e saldo por defeito |
| Limite de horas para um registo ficar por resolver (antes do planeador) | AT + TM | um número em configuração; proposta: 14 horas |
| Envio de emails (recuperação de password, avisos) | TM | enquanto não houver, a password esquecida resolve-se com uma provisória gerada pelo gerente (Fase 7) |
| Âmbito e ordem das Fases 9 a 15 face ao piloto | AT | **Decidido pelo TM a 2026-10-27.** No piloto entram as Fases 9 a 13, ligadas desde o arranque (a proposta era deixar a 11, a 12 e a 13 opcionais). A 14 constrói-se já, antes do piloto, e fica desligada nele; liga-se casa a casa depois de algumas semanas de SAF-T real e fichas validadas. A 15 vem depois da 14. Falta a AT tomar conhecimento |
| Catálogo de artigos do grupo ou de cada casa | AT + TM | **Decidido a 2026-10-27: de cada casa.** O modelo do stock não muda. As fichas (Fase 13) e os fornecedores (Fase 11) continuam ligados aos artigos de cada casa pelo nome e pela unidade, e a transferência cria o artigo no destino se faltar |
| Trabalhador que trabalha em mais de uma casa | AT, com o contabilista | **Decidido a 2026-10-27: uma casa principal** (o empregador), com a ficha, o saldo de férias e o fecho do mês; pica e tem turnos nas outras. Feito (Fase 9). Falta o contabilista confirmar que o fecho e a exportação na casa principal, com as horas de todas, lhe servem |
| Várias casas com o mesmo NIF | TM, com o cliente de teste | distinguem-se pela série dos documentos no SAF-T; confirmar como o POS numera as séries (Fase 10). Já está feito: cada casa indica as suas séries nas regras de vendas, e sem elas a importação é recusada |
| Hora de corte do dia de serviço nas vendas | AT + TM | **Decidido pelo TM a 2026-10-27: 5h por omissão**, configurável por casa entre as 0h e as 11h nas Regras de vendas (Fase 10), como já estava. Falta a AT tomar conhecimento |
| Serviço (almoço, jantar) nas vendas por hora trabalhada | AT + TM | **Decidido pelo TM a 2026-10-27: por uma hora de mudança por casa**, 17h por omissão, nas Regras de vendas. Os turnos guardados não serviam: sobrepõem-se (turnos corridos, áreas diferentes) ou faltam. Feito (Fase 10). Falta a AT tomar conhecimento |
| Operador do POS (`SourceID`) ligado ao trabalhador, para vendas por empregado | AT, com jurista | toca em RGPD e na relação laboral; fica desligado até haver decisão (Fase 10) |
| Stock negativo causado pelas vendas | AT + TM | **Decidido pelo TM a 2026-10-27:** só os movimentos de origem venda deixam o stock negativo; o artigo fica assinalado «Stock negativo, contar» até a contagem seguinte o acertar (Fase 14). Falta a AT tomar conhecimento |
| Refeições do pessoal e consumos internos no processamento salarial | AT, com o contabilista | formato e conteúdo do mapa mensal da Fase 12 |

---

## 13. Referência ao plano de produto

As tarefas P0-01 a P0-09, P0-20, P0-21 e P0-24 são do AT — definição de requisitos, desenho de fluxos, cenários de teste e guia do cliente piloto. Não são trabalho de engenharia e não estão detalhadas aqui; entram neste plano como dependências de entrada das fases, indicadas em cada uma.

---

## 14. Registo de progresso

Uma linha por sessão de trabalho, a mais recente em cima. Preencher sempre antes de terminar a sessão — ver o protocolo na secção 0.

O campo **Próximo passo** é o mais importante: é o que a sessão seguinte lê primeiro.

| Data | Fase | O que foi feito | Por fechar | Próximo passo |
|---|---|---|---|---|
| 2026-12-17 (34ª) | F e todas | **Primeiro deploy em produção.** VPS Hetzner CPX22 em Helsínquia (Ubuntu 24.04): utilizadores `deploy` e `opero`, SSH só por chave e sem `root`, `ufw`, `fail2ban`, PostgreSQL 16 só em `localhost`, gunicorn (3 workers, cerca de 130 MB) em systemd, **Caddy com o módulo do Cloudflare e certificado wildcard** `*.opero.com.pt` por desafio DNS (verificado de fora: HTTPS, redirecionamento de HTTP, HSTS, 404 em subdomínio sem grupo). `check --deploy` só com o `security.W021` (HSTS sem `preload`, de propósito). **Grupo `teste` criado** pelo `/admin/` e entrada confirmada em `teste.opero.com.pt`. **Backups prontos e restauro testado:** Scaleway (`fr-par`), `age` em vez de `gpg`, script `/usr/local/bin/opero-backup.sh` e temporizador às 04:30 UTC, regra de 30 dias no bucket, chave privada só no cofre; descarregado do Scaleway, decifrado e restaurado numa base temporária com as contagens iguais às da real. **`docs/deploy.md` reescrito com o que aprendemos:** `sudo` e `deploy`, `python3.12-venv` e `build-essential`, `cd /srv/opero` antes do `sudo -u opero`, gerador de chave sem símbolos, token do Cloudflare com `Zone Read`, instalação do Caddy personalizado, `validate` com o ambiente carregado, `cd /` no script de backup. Nenhum código da aplicação mudou. | Monitor de disponibilidade e Sentry por fazer. Alarme de falha do backup por fazer; ver a primeira corrida automática das 04:30; repetir o restauro com dados reais. Aceitar o DPA do Scaleway. A secção 9 (atualizar) do `deploy.md` ainda não foi corrida. Por commitar: `docs/deploy.md`, `plan.md`, `todo.md` (ramo `dominio-e-deploy`). | Fazer o commit e o PR dos documentos. Depois: monitor (UptimeRobot) e Sentry, grupo real do Peco no endereço certo, SAF-T real do Peco (F6), testes em tablet e telemóvel (F5). Continuam a bloquear o piloto: validação legal do registo de horas (F4), SAF-T real ao cêntimo (F6) e testes em dispositivos reais (F5). |
| 2026-12-16 (33ª) | F e todas | **Hosting, domínio e backups decididos pelo TM.** VPS na UE com Caddy, gunicorn e PostgreSQL 16 na mesma máquina: **Hetzner CPX22 numa VPS nova só do Opero** (o TM já tem conta e outra VPS de outro projeto, que não se reutiliza por isolamento de dados). **Backups: `pg_dump` diário cifrado com gpg, 30 dias, em Scaleway Object Storage** (França, S3, conta separada da Hetzner). **Domínio:** o `opero.pt` já estava registado por terceiros; o TM escolheu e registou o **`opero.com.pt` na PTServidor** (14,63 € + IVA por ano) e passou os nameservers para o Cloudflare (verificado só em leitura no painel e confirmado pelo DNS). **Mantém-se um subdomínio por empresa**; página pública por empresa e domínio próprio do cliente ficam para depois do piloto. **Edição de turno vista no browser** com uma base descartável: criar, publicar, editar 09:00–17:00 para 09:00–18:00, volta a rascunho, «Alterados 1» ao publicar, republicar. **PR #3** (commits `2555d53` e `d4e85e6`): CI verde, e **o PostgreSQL 16 correu pela primeira vez** (`migrate` e `pytest --migrations`); fundido na `main`. **`docs/deploy.md` novo:** runbook de 12 secções (máquina, Cloudflare, PostgreSQL, app, systemd, Caddy com certificado wildcard, backups com restauro, atualizações, monitorização, lista do primeiro deploy). **Troca `opero.pt` por `opero.com.pt`** em 10 ficheiros de código, testes e configuração (a migração `core/0004` só mudou o texto de ajuda, sem migração nova); o histórico em `docs/historico/` ficou como estava. 789 testes, ruff limpo, `makemigrations --check` sem alterações. | A zona do Cloudflare por ver «Active». VPS e conta e bucket do Scaleway por criar. Versionamento ou bloqueio de objetos do Scaleway a verificar. O `docs/deploy.md` nunca foi executado: itens `[verificar]` (instalar o Caddy com o módulo do Cloudflare, comportamento da PWA depois do deploy, passos para criar o primeiro grupo no `/admin/`). Restauro de backup por testar. Edição de turnos a 375px por ver. Por commitar (ramo `dominio-e-deploy` proposto). | Criar a VPS CPX22 e os registos DNS `@` e `*` no Cloudflare, e seguir o `docs/deploy.md` até ao primeiro deploy; depois o restauro testado. Continuam a bloquear o piloto: validação legal do registo de horas (F4), SAF-T real do Peco ao cêntimo (F6) e testes em dispositivos reais (F5). |
| 2026-12-11 (32ª) | 6 e todas | **Testes que dependiam do dia em que se corriam:** os dois que falhavam a 2026-12-05 (`test_cancela_pendente_e_futuro_aprovado`, `test_rest_day_not_deducted`) e um terceiro que falhou a 2026-12-10 (`test_ausencias_com_filtro`) escolhiam datas a partir de hoje e caíam no Natal, no 8 de dezembro ou num fim de semana; o `test_rest_day_not_deducted` descontava o feriado duas vezes. Corrigidos só os testes (`_periodo` em `test_ausencias.py`, semana sem feriados no `proxima` de `test_turnos.py`, primeiro dia útil em `test_exportacoes.py`, `test_calendario_ferias.py` e `test_analise_pessoas.py`), mais 3 com o mesmo defeito. A suite passou com a data simulada em 13 dias de risco (Natal, passagem de ano, véspera de Sexta-feira Santa, Corpo de Deus, domingo, fim de fevereiro). **Editar um turno no planeador** (decisão do TM): lápis no painel da célula com início, fim e área; mantém o nome do turno guardado; um publicado volta a rascunho e conta como «alterado»; guardar sem mudar nada não faz nada («Nada mudou»); os turnos em reserva e os a remover não se editam. `update_shift` atómico, já não apaga a área quando não se indica (`_MANTER`) e devolve se mudou; 28 testes em `tests/test_turnos_editar.py`. **Férias sem dias de trabalho** (decisão do TM): a regra R-067 fica; a recusa passa a dizer «só fins de semana, feriados, folgas ou dias sem turno na escala publicada», com teste. **Ponto da equipa e Fecho do mês:** o seletor do dia ou do mês e a exportação na mesma linha, como nas Receções; «Aprovar todos os pontos» no cabeçalho. Visto em Chrome headless a 1280px e 375px, com uma base de dados descartável. Decisões do TM, com teste: a seta → do Fecho do mês chega ao mês atual; aplicar um turno guardado em lote salta quem já tem esse turno no dia, mesmo com as horas mudadas. 789 testes, ruff limpo. | Edição de turnos vista no browser a 2026-12-16 (lápis, formulário, «Turno alterado», volta a rascunho, «Alterados 1» ao publicar), com uma base descartável; só falta vê-la a 375px. A 375px o avatar sobrepõe-se ao seletor da casa na barra de topo (já antes). Por commitar. | Ver no browser a edição de um turno no planeador. Commit e push. Depois, o bloco F: escolher o hosting (F1) e o deploy (F2). |
| 2026-12-05 (31ª) | 0 | **Grelha do backoffice com os números do wireframe de Michael Filipiuk** (ui-catalogue, «Dashboard Layout Spacing and Padding Demonstration»), a pedido do TM: rail de 185px a toda a altura, com o logo em cima e a conta em baixo (o cartão de perfil fica só na gaveta do telemóvel); barra de topo e conteúdo com 20px de margem; no dashboard, 20px entre linhas e colunas de cartões; **12px dentro de todos os cartões** (`--pad-cartao`, classes `p-cartao`/`px-cartao`, também nas pontas das tabelas e nos talões), em todos os ecrãs do backoffice e da app do colaborador. Ficam com 24px os modais, os toasts e o quiosque (ecrãs de toque no tablet). **Botão de apagar com confirmação no sítio** (`components/apagar.html`, do «Delete Confirm Microinteraction» de Nitish Khagwal): o círculo com o caixote abre-se em «Confirmar»/«Cancelar». Usado direto na Configuração, nos turnos do planeador, nas categorias (sai o modal; o servidor já explica quando tem artigos) e no fornecedor sem histórico (antes apagava sem confirmar). No trabalhador e no registo de ponto, confirmar abre o modal das consequências, como manda a secção 9. As pílulas abrem por cima da linha, sem mexer na tabela, e o círculo estica até elas. Também no «Apagar» do ponto do dia e dos registos sobrepostos (confirmar leva ao modal do registo), no «Tirar acesso» e no «Tirar deste fornecedor». **Editar com lápis:** nas linhas, Editar/Renomear/Alterar passam a botão redondo com o lápis (`.icone-acao`: Configuração, categorias, casas, consumos); nos botões com texto, o lápis junta-se ao texto (`botao.html` ganha `icone`: trabalhadores, fornecedor, ficha técnica, menu do stock). **Consumos: «Anular» passa a «Apagar», sem motivo** (caixote, também na app do colaborador, a 48px). Por baixo continua a ser a anulação (uma entrada repõe o stock; o modelo e o histórico do stock não apagam nada): só deixou de pedir motivo. O gestor vê os apagados esbatidos, com «Apagado por … a …»; o colaborador deixa de os ver. **Gráficos mais interativos** (a partir do ui-catalogue, «Charts and Graphs»): as vendas por dia passam a colunas HTML finas (até 24px, 4px de raio), com grelha de valores redondos e um resumo por baixo (total, média por dia com vendas, melhor dia); ao passar o rato, a coluna realça, as outras esbatem e uma dica escura mostra o valor. A evolução do preço ganha área sombreada, mira vertical que salta para a receção mais próxima, e textos em HTML (antes encolhiam no SVG). Teclado: setas, Home e End, com anúncio para o leitor de ecrã. Os números dos cartões do dashboard e das Vendas contam até ao valor; a variação das Vendas é uma pílula verde ou vermelha com seta. JS em `static/js/graficos.js`, sem bibliotecas. **Análise e Vendas, mais três gráficos:** vendas por mês com 3 meses · 12 meses · Tudo (todo o histórico, `sales.reports.por_mes`); o mapa dia da semana × hora passa a interativo (dica, setas nas duas direções, escala Menos/Mais) e entra também na Análise; linhas de tendência nos cartões das Vendas e na tabela da Análise, só até ao último dia importado. Corrigido: o comentário `{# #}` de várias linhas do rail (desta sessão) saía como texto no topo de todas as páginas da gestão; há teste. A folha da página passa a `overflow-clip` (o `overflow-hidden` deixava o JS deslocá-la). Visto em Chrome headless isolado. Tokens `rail`, `contentor`, `intervalo` e `cartao` em `tailwind.config.js`. Os 751 testes que passavam continuam a passar; os 2 que falham (`test_cancela_pendente_e_futuro_aprovado`, `test_rest_day_not_deducted`) já falhavam antes. | Não visto no browser dentro da app | Ver no browser o dashboard, o botão de apagar num ecrã real, uma tabela (Stock), um formulário (Trabalhador) e a app do colaborador no telemóvel, a ver se os 12px apertam demasiado |
| 2026-11-14 (30ª) | todas | **Arrumação do projeto pasta a pasta, a pedido do TM** (ramo `organizacao`, um commit por pasta). Raiz e `config`: `wsgi.py` em settings.prod por omissão (o gunicorn nunca arranca com DEBUG), `asgi.py` e `cloudflared.exe` fora (o túnel é o `localhost.run`), `.mcp.json` e `brag-output/` ignorados, o docx em `docs/`. `core`: o aviso do CSS vê os mesmos ficheiros que o Tailwind, o Tailwind deixou de varrer o `.venv` (CSS igual, de ~12 s para ~1 s), 4 ícones sem uso fora (o `sino` fica para o push), ligação «Admin da plataforma» no menu da conta, só para superutilizadores (o `/admin/` não separa grupos). `accounts`: os grupos do Django saíram (0 permissões; migração `accounts/0005`), o tablet só aceita cookies com a casa (os de antes da Fase 7 têm de ser ativados de novo), a página do endereço aceita o que se copia do browser. Bugs corrigidos, cada um com teste a falhar antes: datas inexistentes (31/02) e ids que não são número no endereço davam 500 em 11 ecrãs (`core.utils.data_do_texto`, `id_do_texto`, `mes_do_texto`); `/pedidos/<id>/<qualquer coisa>/` recusava o pedido de ponto ou de férias; o aviso «Sobrepõe aprovado» não sabia de manhã e tarde; um número estragado no SAF-T dava 500 em vez de mensagem; as compras usavam `date.today()` (UTC). Limpezas: ramos «sem casa» que os mixins já recusam, `desvios_do_dia`, `ShiftTemplate.bounds`, `User.is_backoffice`, `kiosk/throttle.py`, `UNIDADES_CURTAS` (o texto da encomenda usa `core.formatos`), comentários com decisões já tomadas. `plan.md` dividido: as fases foram para `docs/fases.md` e o registo antigo e as notas de desvio para `docs/historico/registo.md`; secção 3 refeita. 753 testes. | `update_shift` só nos testes (não há ecrã para mudar as horas de um turno). `static/img/logo-opero.png` sem uso. O «Estado por fase» das Fases 1 a 4 não foi revisto. Não visto no browser. Ramo sem push nem merge. | Rever o ramo `organizacao` com o TM, push e PR. Decidir o `update_shift` e o logo claro. Depois, o bloco F (caminho até ao piloto). |
| 2026-11-08 (29ª) | todas | **Os 49 minors da revisão geral resolvidos** (ramo `minors-revisao`, cada um com teste; registo em `docs/superpowers/plans/2026-11-07-revisao-geral-registo.md`). Decisões do TM: login limitado por email e IP; meios-dias de manhã ou de tarde (manhã + tarde no mesmo dia aceita-se; migração `vacations/0007`); cartão «Ausentes hoje» com até 6 pessoas. Também: tabela da cache criada no `migrate` (`core/0005`, já não é preciso o `createcachetable` no runbook), Sentry sem variáveis locais, CI uma vez por PR, ruff com teto de versão, páginas de erro com o título num só sítio, meses em minúscula em todo o lado (filtro `data`), «hoje» de madrugada pelo dia de serviço nas férias e nas horas previstas, Ponto do dia com quem já saiu nos dias em que trabalhou, data de saída na ficha (e não antes do início), perfis pelo mapa de permissões, «Mais ações» com o nome da linha e em `/componentes/`, separadores da Análise com o período, unidades das fichas como no stock. 705 testes. | O `incr` da `DatabaseCache` continua a não ser atómico. Não visto no browser. Ramo sem push nem merge. | Rever o ramo `minors-revisao`, push e PR. Depois, o bloco F (caminho até ao piloto). |

As 48 sessões anteriores e as **Notas de desvio** estão em [`docs/historico/registo.md`](docs/historico/registo.md). Um desvio novo ao plano escreve-se lá e corrige-se também a secção do plano que ele muda.
