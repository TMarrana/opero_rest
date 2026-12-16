# Opero Rest — Fases de implementação

> Saiu do `plan.md` (secção 8) a 2026-11-14, sem mudanças no texto. É a especificação
> de cada fase e o histórico das caixas marcadas. O estado de cada fase está no
> `plan.md`, em «Estado por fase».


Ciclos curtos de uma semana, com revisão semanal AT + TM. Estimativas técnicas a confirmar por TM antes de fechar cada sprint.

### Fase 0 — Fundação e sistema de design
*Corresponde a P0-10 e P0-11. Depende de: P0-01 a P0-05 (AT).*
**Estado:** ✅ Concluída

- [x] `git init`, `.gitignore`, dependências, apagar `main.py`.
- [x] Projeto Django, settings por ambiente, `.env.example`.
- [x] `core.Restaurant`, `TimeStampedModel`, `accounts.User` custom — **primeira migração**.
- [x] Groups por perfil e mixins de permissão em `core/mixins.py`.
- [x] Login por email e password, logout, redirecionamento por perfil.
- [x] Tailwind standalone em watch; tokens de cor e tipo em `input.css`; fontes locais.
- [x] `base_manage.html`, `base_staff.html` e a biblioteca `components/` completa — botão, campo, badge, talão, tabela, modal, toast.

**Construir os componentes antes dos ecrãs.** É o que impede a deriva visual módulo a módulo, e é a razão pela qual o sistema de design entra na Fase 0 e não no fim.

*Aceitação:* um utilizador entra, vê o shell correto para o seu perfil, e a página de componentes mostra todos os elementos nos seus estados.

---

### Fase 1 — Stock, ponta a ponta
*P0-16, P0-17, P0-18. Depende de: Fase 0, P0-03, P0-04, P0-05 (AT).*
**Estado:** 🟡 Em curso

Módulo central e primeiro a ser construído, por decisão explícita do docx: é a necessidade declarada inegociável e dá valor direto ao gerente e ao responsável de stock.

- [x] CRUD de categorias e artigos.
- [x] `register_movement()` com a invariante 1 garantida por transação e lock.
- [x] Registo de movimento via HTMX, sem recarregar a listagem.
- [x] Listagem com pesquisa, filtro por categoria e filtro **"Stock baixo"**.
- [x] Badge `chama` no artigo com `current_stock <= minimum_stock`; contador no topo do módulo.
- [x] Histórico de movimentos em talões, com filtro por artigo e por período.

Alertas são visuais. Sem email, SMS ou notificações nesta fase.

*Aceitação (docx):* um responsável de stock cria um artigo, regista uma entrada ou saída, e confirma que o stock atual foi atualizado e que o movimento ficou guardado no histórico.

---

### Fase 2 — Pessoas
*P0-13, P0-14, P0-15. Depende de: Fase 0, P0-02, P0-08, P0-09 (AT).*
**Estado:** 🟡 Em curso

- [x] CRUD de trabalhadores, com associação opcional a um `User`.
- [x] Ponto no backoffice: vista da equipa por dia, identificação de entradas ou saídas em falta, correção de registo com autor e motivo obrigatórios.
- [x] Férias: lista de pendentes, aprovar ou recusar com observação, histórico por trabalhador, aviso visual de sobreposição com pedidos aprovados.

*Aceitação (docx):* um colaborador regista entrada e saída no mesmo dia e o gerente consulta esse registo no histórico da equipa. Um colaborador pede férias e recebe uma decisão do gerente, ficando todo o processo em histórico.

---

### Fase 3 — Vista do colaborador e PWA
*Fora do docx — requisito do TM. Depende de: Fase 2.*
**Estado:** 🟡 Em curso

> **A Fase 7 substitui parte desta fase:** o login por PIN, o botão de ponto no telemóvel, a fila offline e o modo quiosque com sessão. Os itens ficam abaixo como histórico. Desta fase continuam em vigor o histórico próprio, o pedido de férias e a PWA.

- [x] Login por PIN e ecrã de seleção de trabalhador no dispositivo do restaurante.
- [x] Ecrã de ponto com o botão de estado descrito na secção 5.
- [x] Histórico próprio em talões; totais do dia e da semana em mono.
- [x] Pedido de férias em três campos: início, fim, observação.
- [~] `manifest.webmanifest`, ícones, service worker com o shell em cache.
- [~] Marcações feitas offline entram em fila e sincronizam ao voltar a rede — com o timestamp do momento da marcação, não do envio.
- [~] Falhas de sincronização visíveis: cada marcação da fila mostra o estado, «por enviar» ou «recusada», e o envio aparece num toast. Uma marcação recusada mostra o motivo que o servidor devolveu (JSON 409) até o colaborador a dispensar. A marcação guarda a ação que o botão mostrava (`acao`), e por isso nunca é aplicada ao contrário. Também guarda quem marcou (`trabalhador`), e por isso só sincroniza na sessão dessa pessoa. *Falta verificar num browser real.*
- [~] Modo quiosque no tablet partilhado: o dispositivo ativado é marcado como partilhado ou pessoal. No partilhado, a sessão PIN termina logo a seguir a cada marcação, e o ecrã de PIN mostra o nome, a ação e a hora (secção 5). No pessoal, a sessão mantém-se. *Falta verificar num tablet real.*

*Aceitação:* um colaborador instala a aplicação no telemóvel, entra com PIN e marca entrada e saída em **menos de 5 segundos e 2 toques**, sem formação prévia.

---

### Fase 4 — Dashboard, estabilização e piloto
*P0-19, P0-22, P0-23. Depende de: Fases 1 a 3, P0-20 e P0-21 (AT).*
**Estado:** 🟡 Em curso

- [x] Dashboard do gerente, sem gráficos sofisticados: contador de artigos com stock baixo, últimos movimentos, pedidos de férias pendentes, quem está em turno.
- [ ] Correção de bugs P0 e P1 encontrados nos testes funcionais do AT.
- [ ] Ambiente de demonstração: domínio, hosting, HTTPS, backups, utilizadores de teste. *(bloqueado pelas decisões de hosting/domínio da secção 12)*
- [x] Fixtures de dados de exemplo para demonstração e para o percurso dos quatro perfis. *(`python manage.py demo`, idempotente)*
- [ ] Validação jurídica do registo de tempos antes do piloto (BR-001, secção 12): conteúdo mínimo do registo, prazo de conservação, mapa de horário de trabalho e o que uma inspeção da ACT pede para ver. O piloto não arranca sem esta resposta.
- [ ] Testar a PWA nos telemóveis reais do piloto, em iOS e Android, incluindo as limitações de notificações push e de localização no iOS (BR-004). Decide se as trocas de turno (P2) podem depender de push.
- [ ] Documentação RGPD mínima para vender: acordo de tratamento de dados (DPA) com o restaurante, lista de subcontratantes e alojamento na UE (BR-006). Não é preciso certificação no MVP.

---

### Fase 5 — Ponto e ausências, segunda iteração
*Fora do docx. Vem do estudo da Factorial (`re-factorial/clone/prd.md`, prioridade P1). Depende de: Fases 2 e 3 e da validação jurídica do registo de tempos (secção 12).*
**Estado:** 🟡 Código completo e testado, incluindo o critério de aceitação (`tests/test_fecho_mes.py::test_aceitacao_fase_5`). O TM arrancou-a a 2026-10-24 sem esperar pela aprovação da AT (ver Notas de desvio); a 2026-10-27 decidiu que entra no piloto. Falta a revisão visual e o teste no telemóvel.

O MVP regista entradas e saídas. Esta fase dá ao gerente o que precisa para fechar o mês e prová-lo ao contabilista ou a uma inspeção. A ordem dos blocos é a de construção: cada um assenta no anterior.

**Modelo de dados e persistência**

- [x] `core.WorkArea` (`restaurant`, `name`, `archived_at`): cozinha, sala, bar. O dispositivo do restaurante passa a estar associado a uma área, e cada marcação herda a área do dispositivo onde foi feita.
- [x] `TimeEntry.work_date`: o dia de trabalho é o dia da entrada, e um turno das 19h às 2h conta todo no dia em que começou. Uma data migration preenche o campo a partir de `check_in`. Hoje os totais da vista staff já seguem esta regra (`staff/views.py::_totais`), mas a vista da equipa (`TeamDayView`) mostra o mesmo turno nos dois dias. As duas passam a agrupar por `work_date`.
- [x] `TimeEntry.work_area` e `TimeEntry.source` (quiosque, telemóvel, gerente).
- [x] Pausas: `attendance.BreakType` (`name`, `paid`, `archived_at`) e `attendance.Break` (`entry`, `start`, `end`, `break_type`). As pausas não pagas não contam para os totais. Na primeira versão as pausas são marcadas à mão; as pausas automáticas ficam para depois. Só se inicia uma pausa com a entrada marcada, e só pode haver uma pausa aberta de cada vez (R-004). Os tipos de pausa arquivam-se em vez de se apagarem, porque as pausas já registadas apontam para eles (R-006). Fechar o turno com uma pausa aberta fecha também a pausa.
- [x] Histórico de correções: hoje `correct_entry()` escreve por cima do registo e o valor anterior perde-se. Cada correção passa a guardar os valores antigos e os novos, com autor, motivo e data. Os campos `corrected_by`, `correction_reason` e `corrected_at` do `TimeEntry` passam a ser derivados da última correção, e uma data migration cria uma linha de histórico para cada correção já feita. Na vista da equipa, o histórico de correções de um registo aparece em talões (secção 4).

**Ecrãs do ciclo principal**

- [~] Ecrã de ponto do colaborador com pausa: em turno, o ecrã mostra «Iniciar pausa» e «Saída»; em pausa, mostra «Terminar pausa». Continua a ser um único botão de estado principal (secção 5), e cumpre a aceitação da Fase 3 (5 segundos, 2 toques). *Feito e testado no servidor, incluindo pausas da fila offline. Falta ver no telemóvel e decidir se o estado «em pausa» (contorno `aco`, sem cor) se lê bem. Desde a Fase 7, este ecrã está no tablet partilhado e não no telemóvel.*
- [x] Pedido de correção pelo colaborador (`attendance.CorrectionRequest`: `entry`, `kind` com criar, alterar ou apagar, valores antigos e novos, `status`, `decided_by`). O gerente aprova ou recusa, e a decisão fica registada no histórico de correções.
- [x] Registos por resolver: uma entrada sem saída que passe de um limite fixo (valor a decidir, por exemplo 14 horas) fica pendente e não conta para os totais até ser resolvida (R-013). O colaborador vê o aviso no ecrã de ponto e pode propor a hora de saída com um pedido de correção. O gerente vê o número de registos por resolver no dashboard. Na Fase 6 este limite passa a vir das horas previstas no turno.

**Ausências**

- [x] Tipos de ausência (`vacations.AbsenceType`: `name`, `color`, `deducts_balance`, `requires_approval`, `requires_attachment`, `half_days`). `VacationRequest` ganha `absence_type`, `half_day` e `days_taken`. As férias passam a ser um tipo entre outros: falta justificada, baixa, licença parental, formação. Os tipos de origem vêm na data migration, e os tipos já usados arquivam-se em vez de se apagarem. Um tipo que não exige aprovação fica aprovado logo que é pedido (R-051).
- [x] Regras do ciclo de vida do pedido:
  - Um pedido registado pelo gerente em nome de um trabalhador nasce aprovado e fica com o gerente como decisor (R-057). Isto substitui o desvio de 2026-09-04, em que esse pedido nascia pendente.
  - O colaborador pode cancelar um pedido pendente ou um pedido aprovado ainda no futuro. Usa-se o estado `CANCELADO`, que já existe no modelo mas não tem nenhum fluxo que o use. Pedidos com datas passadas o colaborador já não cancela (R-056).
  - Um pedido recusado não volta a aprovado, e a decisão chega ao colaborador com a observação do gerente (R-055, já garantido por `decide_request()`).
- [x] Saldo anual (`vacations.Allowance`: `worker`, `year`, `days`, `carried_over`, `carry_over_expires_on`). O saldo aparece no pedido e na decisão. O valor por defeito português (22 dias úteis) está por validar (secção 12).
  - Os dias só se descontam quando o pedido é aprovado (R-053). Os dias transitados do ano anterior gastam-se primeiro e caducam na data definida (R-066).
  - Um pedido que exceda o saldo disponível mostra um aviso a `chama` ao gerente, mas não é bloqueado: em Portugal a decisão é do gerente.
  - Ficam de fora a proporcionalidade, os escalões de antiguidade e os contadores alternativos, salvo se a validação jurídica disser o contrário (Q-008).
- [x] Feriados (`vacations.Holiday`: `restaurant`, nulo para os nacionais, `date`, `name`, `half_day`). Os feriados nacionais vêm de origem, os municipais são acrescentados por restaurante, e o cálculo de `days_taken` não conta feriados nem folgas.
  - Até haver planeador (Fase 6), `days_taken` conta os dias úteis, de segunda a sexta, sem os feriados. A partir da Fase 6, os dias sem turno planeado e as folgas também deixam de contar (R-037, R-067).
  - Num restaurante as folgas raramente calham ao fim de semana. A regra legal para quem trabalha ao sábado e ao domingo está por confirmar (Q-001).
- [x] Períodos bloqueados (`vacations.BlockedPeriod`: `restaurant`, `start`, `end`, `absence_types`, `exempt_workers`). Um pedido que caia num período bloqueado é recusado na submissão, com uma mensagem que diz porquê. Os períodos bloqueados aparecem no formulário de pedido antes de o colaborador escolher as datas (R-060).

**Fecho do mês**

- [x] `attendance.MonthClose` (`restaurant`, `month`, `worker`, `approved_by`, `approved_at`). O gerente aprova o mês por trabalhador, e só o pode fazer quando não restam registos por resolver nem pedidos de correção pendentes. Se faltar resolver alguma coisa, a aprovação é recusada com uma mensagem que diz quantos trabalhadores e quantos registos faltam, e com uma ligação para eles (R-016). Também se pode aprovar de uma vez todos os trabalhadores que estão prontos.
- [x] Aviso no dashboard: a partir do dia 1, «O mês anterior está por fechar», com o número de trabalhadores por aprovar. Não há email, de acordo com a regra da Fase 1 sobre alertas.
- [x] Depois de aprovado, um mês fica bloqueado: não aceita correções, registos manuais nem pedidos de correção. Para reabrir, é preciso uma ação explícita, auditada e com motivo.
- [x] Exportação do mês aprovado (CSV na primeira versão), num formato a acordar com o contabilista (secção 12). Conteúdo mínimo provisório: uma linha por trabalhador e por dia de trabalho, com entrada, saída, pausas não pagas, horas trabalhadas, área e ausência com o seu tipo. No fim vêm os totais do mês por trabalhador. É isto que substitui a integração com payroll (BR-005).

*Invariantes novas: 7, 8 e 9, já na secção 6.*

*Aceitação:* um colaborador marca entrada, uma pausa não paga e saída num turno que passa a meia-noite. O gerente vê o turno num só dia, com a pausa descontada. O colaborador pede uma correção, que o gerente aprova, e o valor anterior fica no histórico. Por fim, o gerente aprova o mês e exporta-o, e a partir daí o mês recusa alterações.

---

### Fase 6 — Planeador de turnos
*Fora do docx. Vem do estudo da Factorial (prioridade P1). Depende de: Fase 5 (áreas de trabalho, tipos de ausência). Âmbito decidido pelo TM a 2026-10-27: entra no piloto, ligada.*
**Estado:** 🟡 Código completo e testado, incluindo o critério de aceitação (`tests/test_turnos.py::test_aceitacao_fase_6`). Falta ver o planeador num browser: ainda ninguém o viu.

Módulo novo, numa app `shifts`. É o primeiro passo do ciclo semanal do gerente: planear e publicar a semana, e depois comparar o planeado com o realizado.

- [x] `shifts.ShiftTemplate` (`restaurant`, `name`, `start`, `end`, `work_area`, `color`): turnos guardados, como «Almoço», «Jantar», «Fecho» ou «Dobra». Um restaurante tem entre 3 e 6. Arquivam-se em vez de se apagarem.
- [x] `shifts.Shift` (`worker`, `start_at`, `end_at`, `work_area`, `state` com rascunho, publicado ou reserva, `template`). A grelha semanal é organizada por trabalhador e pode ser filtrada por área. Os turnos da noite usam o mesmo `work_date` do ponto, isto é, contam no dia em que começam.
- [x] Criar turnos em lote: aplicar um turno guardado a vários trabalhadores e a vários dias de uma vez (R-034).
- [x] Copiar a semana anterior, com os turnos e as folgas. O que é copiado nasce em rascunho (R-038).
- [x] Folgas (`shifts.RestDay`: `worker`, `date`, `state`). Uma folga não desconta dias de férias (R-037).
- [x] Ausências no planeador:
  - Uma ausência pendente aparece riscada e não conta como conflito.
  - Quando se aprova uma ausência de dia inteiro, o turno desse dia passa a «reserva», que só o gerente vê. Assim o gerente fica a saber que tem um buraco no planeamento (R-033).
  - Se a ausência for cancelada, o turno volta a rascunho.
- [x] Conflitos a `chama`, que impedem a publicação (R-032):
  - dois turnos sobrepostos para a mesma pessoa;
  - um turno num dia de ausência aprovada ou de folga;
  - menos de 11 horas de descanso entre o fim de um turno e o início do seguinte. O valor está por confirmar (Q-001), e é aqui que o Opero Rest faz melhor do que a Factorial, que só aplica esta regra no plano Enterprise.
- [x] Publicar a semana: o colaborador só vê os turnos publicados (R-030). Antes de publicar, o gerente vê o que mudou desde a última publicação e quem é afetado. Um turno publicado pode voltar a rascunho com uma ação explícita, e editá-lo exige nova publicação. Ao contrário da Factorial, que não deixa despublicar (B-007), aqui pode-se. Na primeira versão não há push nem email: o colaborador vê a mudança da próxima vez que abre a aplicação.
- [~] Editar um turno no painel da célula do planeador (lápis): muda as horas e a área, e um turno feito a partir de um turno guardado mantém o nome dele. Um turno publicado volta a rascunho e conta como «alterado»; guardar sem mudar nada não faz nada («Nada mudou»). Os turnos em reserva (ausência aprovada) e os que estão para remover não se editam. Decidido pelo TM a 2026-12-11. *Testado (`tests/test_turnos_editar.py`); falta ver no browser.*
- [~] A vista staff ganha «Os meus turnos», um quarto elemento além dos três que a secção 5 previa, o que é uma alteração a validar visualmente.
- [x] Planeado contra realizado: as horas previstas no turno substituem o limite fixo dos registos por resolver da Fase 5. Na vista da equipa, cada registo aparece ao lado do turno previsto, e um atraso ou uma saída fora do previsto ficam assinalados.
- [x] Na marcação de saída, quando o colaborador já passou bastante da hora prevista, o ecrã pergunta se a saída é agora ou se foi à hora prevista e esqueceu de marcar (R-012). Decidido pelo TM a 2026-10-27: entra, como pedido. No quiosque, com turno publicado e passados 30 minutos do fim, a Saída passa a «Saí agora» e aparece «Saí às HH:MM». A segunda pica a saída à hora a que acontece e cria logo um pedido de correção para o fim do turno (`MOTIVO_SAIDA_PREVISTA`), que o gerente aprova em Ponto → Pedidos. Sem turno fica o aviso que já havia. Um registo já por resolver não chega a este ecrã: o quiosque oferece a entrada.

*Invariante nova: 10, já na secção 6.*

*Aceitação:* o gerente copia a semana anterior, ajusta dois turnos a partir dos turnos guardados, marca uma folga e vê um conflito com férias aprovadas. Depois de o resolver, publica a semana, e o colaborador vê os seus turnos no telemóvel.

---

### Fase 7 — Quiosque e app do colaborador separados
*Decisão do TM a 2026-10-25. Substitui o login por PIN, o botão de ponto no telemóvel, a fila offline e o modo quiosque da Fase 3. Depende de: Fases 3, 5 e 6.*
**Estado:** 🟡 Código completo e testado, incluindo a aceitação passo a passo nos testes de `tests/test_staff.py` e `tests/test_contas.py`. O quiosque foi visto num browser de secretária. Âmbito aprovado pelo TM a 2026-10-27. Falta um tablet real e a app num telemóvel real.

O ponto passa a ser picado só no tablet partilhado, com nome e código, e a vista do colaborador passa a ser uma app de consulta e pedidos, com email e password (secções 5 e 7).

**Modelo e dados**

- [x] `Worker.kiosk_code` e `Worker.code_set_at`. Uma data migration copia para a ficha os PINs que estavam no `User`, e depois `User.staff_pin` e `User.pin_set_at` são removidos.
- [x] `User.must_change_password`.

**Quiosque (app `kiosk`, em `/quiosque/`)**

- [x] Ecrã de nomes: só num dispositivo ativado, só com trabalhadores ativos e com código, do restaurante do dispositivo.
- [x] Ecrã do código com teclado numérico no ecrã. Bloqueio do código de um trabalhador durante 60 segundos ao fim de 5 falhas.
- [x] Ecrã de ações com as ações possíveis no estado atual, e as pausas como botões ao lado da Saída. Mostra desde quando há uma entrada aberta.
- [x] Marcação com um token assinado de 60 segundos, de uso único, sem login. A origem é «tablet partilhado» e a área vem do dispositivo.
- [x] Confirmação da entrada: saída prevista ou «Sem turno previsto hoje», a saída esquecida que a entrada pôs de lado, os registos por resolver e «Pede a correção na app». Fica até «OK» ou 15 segundos. As outras confirmações são mínimas e duram 5 segundos.
- [~] Sem rede, o ecrã diz que nada foi registado. *Visto no browser com uma resposta de erro do servidor (405). O caso sem rede usa o mesmo aviso (`htmx:send-error`), mas ainda não foi visto com o tablet desligado da rede.*
- [x] Ativação do dispositivo sem modo pessoal. Um cookie antigo em modo pessoal deixa de abrir o quiosque.

**App do colaborador**

- [x] Entrada com email e password (`/conta/entrar/`); `/equipa/` sem sessão leva ao login.
- [x] Ecrã inicial sem botão de ponto, com o estado do dia só para leitura, o turno previsto de hoje, os totais, os registos por resolver e a navegação.
- [x] Remover o `MarkView`, o login por PIN, a fila offline do `app.js` e as sessões PIN (`PIN_SESSION_KEY`, `KIOSK_SESSION_KEY`). Cache do service worker para v5.

**Contas e códigos no backoffice**

- [x] Ficha do trabalhador → «Código de ponto»: definir ou repor, sem exigir conta.
- [x] Ficha do trabalhador → «Conta da app»: criar a conta com email e perfil, gerar uma password provisória (mostrada uma vez), repor a password e mudar o perfil. O gerente só gere contas de Colaborador e Resp. stock; o admin gere todas.
- [x] Mudança obrigatória da password provisória no primeiro login, em qualquer das superfícies.
- [x] `manage.py demo` com códigos para a Marta, o Rui e o gerente, e o gerente com ficha. Uma conta que já tenha ficha fica com ela.

*Aceitação:* o gerente cria a ficha da Marta, define o código e cria a conta da app. No tablet, a Marta escolhe o nome, escreve o código e pica a entrada, e vê a saída prevista. Depois inicia e termina uma pausa e pica a saída, sem que ninguém fique com sessão aberta no tablet. No telemóvel, entra com a password provisória, é obrigada a mudá-la e vê o turno do dia e os totais, sem botão de ponto. O gerente também pica no tablet com o seu código, e o código não lhe abre o backoffice.

---

### Fase 8 — Calendário mensal de ausências
*Pedido do TM a 2026-10-25. Depende de: Fases 5 e 6.*
**Estado:** 🟡 Código completo e testado (`tests/test_calendario_ferias.py`), visto no browser com os dados do `demo`. Falta a revisão do TM com dados reais.

Na área Férias, o gerente vê o mês inteiro de toda a equipa e marca ausências como marca os turnos: clica numa célula e abre um painel.

- [x] `/gestao/ferias/calendario/?mes=AAAA-MM` passa a ser a entrada «Férias» do menu lateral. Tem uma linha por trabalhador ativo e uma coluna por dia, e a navegação entre meses. A lista de pedidos e os saldos ficam a um clique.
- [x] Ausências aprovadas a cheio, na cor do tipo, com as duas primeiras letras do tipo (ou ½ num meio dia). Pendentes só com contorno tracejado. Uma aprovada tapa uma pendente no mesmo dia.
- [x] Fins de semana e feriados sombreados; períodos bloqueados com um filete no cabeçalho; o dia de hoje destacado. Por baixo, quantas pessoas estão fora em cada dia (só as aprovadas). À direita, o saldo de férias disponível no ano.
- [x] Painel da célula, por cima da grelha, à direita, para o mês inteiro caber num portátil:
  - mostra as ausências desse dia, com o tipo, as datas, os dias e o decisor;
  - **marcar ausência** a partir do dia clicado, com o tipo, o início, o fim, o meio dia e uma observação. Fica logo aprovada (R-057), e os turnos desse dia passam a reserva;
  - **aprovar ou recusar** um pedido pendente, com uma observação opcional;
  - **cancelar** uma ausência aprovada que ainda não acabou, com confirmação. Não apaga nada (invariante 6): o pedido fica cancelado, com autor e data, e os turnos em reserva voltam a rascunho.
- [x] `VacationRequest.cancelled_by`: quem cancelou, o colaborador ou o gerente.

*Aceitação:* o gerente abre Férias e vê o mês com as ausências de todos. Clica na célula de um trabalhador, marca cinco dias de férias e vê-os no calendário, com o saldo descontado e a contagem de quem está fora. Aprova um pedido pendente no mesmo ecrã e cancela uma ausência marcada por engano.

---

### Roteiro depois do MVP (Fases 9 a 15)
*Pedido do TM a 2026-10-26. O cliente de teste já consegue extrair o ficheiro SAF-T do POS (Zone Soft). Âmbito decidido pelo TM a 2026-10-27 (secção 12): as Fases 9 a 13 entram no piloto, todas ligadas desde o arranque; a 14 constrói-se já e fica desligada no piloto, para se ligar casa a casa quando o SAF-T real e as fichas estiverem validados; a 15 vem depois.*

A ordem tem uma razão:
1. **Vários restaurantes primeiro**, porque mexe em todos os módulos. Cada fase seguinte já nasce a funcionar com várias casas, em vez de ser corrigida depois.
2. **As vendas logo a seguir**, porque o ficheiro já existe e a leitura não depende de mais nada.
3. **Compras, consumos e fichas técnicas** preparam o abate de stock pelas vendas, que precisa das três.
4. **A análise fecha**, porque cruza tudo.

Cada fase traz a sua exportação em CSV. A Fase 15 junta as análises que cruzam módulos e casas.

### Fase 9 — Vários restaurantes
*Depende de: Fases 0 a 8.*
**Estado:** 🟡 Código completo e testado (`tests/test_varias_casas.py`, `tests/test_trabalhador_varias_casas.py`). O primeiro bloco foi visto no browser com o `demo`; o trabalhador em várias casas ainda não. Âmbito aprovado pelo TM a 2026-10-27.

O mesmo cliente gere várias casas na mesma conta. Cada pessoa vê só as casas a que tem acesso. O Admin do grupo vê todas.

- [x] `core.Organization` (no ecrã, «Grupo») é o cliente.
  - `Restaurant` ganha `organization`, `nif` (validado com o dígito de controlo), `address` e `municipality`. As séries de faturação entram com a Fase 10, que é quem as usa.
  - A data migration (`core/0003`) cria um grupo por restaurante existente. Uma casa criada sem grupo fica sozinha num grupo novo.
- [~] `accounts.Membership` tem os campos `user`, `restaurant` e `role`: o perfil passa a ser por casa.
  - Feito: o Admin do grupo é `User.is_group_admin` com `User.organization`, e tem o perfil de Administrador em todas as casas ativas do grupo. Os mixins leem `request.role`, o perfil na casa ativa. A data migration (`accounts/0004`) dá a cada conta o acesso à casa que tinha; um superuser sem casa passa a Admin do grupo quando há um só grupo.
  - Por fazer: `User.restaurant` e `User.role` continuam como casa e perfil por omissão, e um signal mantém a linha de acesso dessa casa igual a eles. Os Django Groups seguem o perfil por omissão, não o de cada casa; hoje só servem o admin do Django.
- [x] Casa ativa na sessão.
  - Há um seletor no rail do backoffice para quem tem mais de uma casa, e o nome da casa está sempre à vista.
  - Cada página leva a casa em que foi aberta: `X-Opero-Casa` nos pedidos HTMX e `_casa` nos formulários (`static/js/casa.js`). Um POST de outra casa é recusado antes de gravar, com «Mudou para … noutro separador».
  - Quem entra com uma casa de colaborador e tem backoffice noutra entra pela casa do backoffice.
- [x] Isolamento num só sítio: `core.middleware.ActiveRestaurantMiddleware` põe `request.restaurant` e `request.role`, e todas as views filtram com `restaurant_scope(request, …)`.
  - Saíram o «sem restaurante vê tudo» de `restaurant_scope()` e os seis `user.restaurant or Restaurant.objects.first()`.
  - Um objeto de outra casa dá 404, mesmo com o pk certo. Uma conta sem casa recebe 403 no backoffice.
- [x] O tablet do quiosque só mostra os trabalhadores da casa onde foi ativado. Um cookie antigo sem casa deixa de abrir o quiosque, em vez de mostrar a equipa de todas.
- [x] Grupo → Casas e acessos, para o Admin do grupo: criar e editar casas (as sementes de áreas, categorias e tipos de ausência correm na casa nova) e dar, mudar ou tirar o acesso de cada conta a cada casa (`accounts/services.py`). O perfil de uma conta nova começa em Colaborador.
- [~] Separação entre o que é de cada casa e o que é do grupo:
  - são de cada casa, como já eram: o stock, os trabalhadores, o ponto, os turnos, as áreas, os feriados municipais, os períodos bloqueados e o fecho do mês. As vendas serão (Fase 10);
  - serão do grupo: os fornecedores (Fase 11) e as fichas técnicas (Fase 13);
  - o catálogo de artigos é de cada casa (decidido a 2026-10-27, secção 12). As fichas e os fornecedores ligam-se aos artigos de cada casa pelo nome e pela unidade, como já fazem;
  - os tipos de ausência e de pausa ficam por decidir. Até lá, continuam por casa.
- [x] `StockMovement` ganha `origin` (manual ou transferência; as fases seguintes juntam compra, consumo interno e venda) e `transfer`, a ligação à transferência que o gerou. O histórico assinala as transferências.
- [x] Transferência de stock entre duas casas do grupo (`inventory/services.py::transfer_stock()`, modelo `StockTransfer`): uma saída numa e uma entrada na outra, na mesma transação, com a referência `TRF-n`.
  - Os dois artigos têm de ter a mesma unidade, porque não há conversão.
  - Se a casa de destino não tem o artigo, o ecrã cria-o lá, com o mesmo nome, unidade e categoria.
  - Não é preciso ter acesso à casa de destino: é uma entrega à casa irmã.
- [x] Painel do grupo (Grupo → Painel), com uma linha por casa: stock baixo, em turno, por resolver, férias e correções pendentes e mês por aprovar. «Abrir» muda a casa ativa. As vendas entram com a Fase 10.
- [~] Trabalhador em mais de uma casa, com uma casa principal (decidido a 2026-10-27, secção 12). Feito e testado; falta vê-lo no browser.
  - `Worker.restaurant` é a casa principal, a entidade empregadora: a ficha, o código de ponto, a conta, as férias, o saldo e o fecho do mês. `Worker.other_restaurants` são as outras casas do grupo onde a pessoa pica e tem turnos. Escolhem-se na ficha, em «Também trabalha em», que só aparece num grupo com mais de uma casa.
  - `Worker.objects.in_restaurant(casa)` e `core.utils.workers_scope(request, …)` dão quem trabalha na casa: os da casa e os que vêm de outra. `restaurant_scope` continua a dar só os da casa principal, para a ficha, as férias e o fecho do mês.
  - `TimeEntry.restaurant` é a casa onde se picou, e `CorrectionRequest.restaurant` a casa que decide (migração `attendance/0007`; os registos antigos ficaram na casa principal). O ponto do dia, os pedidos, os contadores, o dashboard, o painel do grupo e as vendas por hora trabalhada contam pela casa do registo.
  - Quiosque: o tablet mostra também quem vem de outra casa, e a entrada fica na casa do tablet. Uma entrada aberta noutra casa não se fecha aqui: o ecrã avisa, e picar a entrada deixa a outra por resolver, como uma saída esquecida.
  - Turnos: cada casa planeia os seus. Os conflitos (sobreposição, as 11 h de descanso e a folga) contam os turnos e as folgas da pessoa em todas as casas, e dizem onde está o outro turno. O planeador mostra os turnos publicados de outra casa só para consulta.
  - Ponto do dia: quem vem de outra casa aparece só nos dias em que cá picou ou tinha turno, com «de …». Na app, o pedido de um registo que falta pergunta a casa, e os turnos e o histórico dizem onde foram.
  - Fecho do mês: só na casa principal, com as horas de todas as casas. Um registo por resolver noutra casa impede a aprovação. O CSV ganhou a coluna «Casa».
  - Consumos: quem vem de outra casa consome aqui, e o limite de refeições é o desta casa. O mapa do mês continua por casa (ver Notas de desvio).

*Aceitação:* um grupo com duas casas.
- A gerente da casa A não vê nada da casa B, nem mudando o URL.
- O dono vê as duas no painel do grupo e transfere 5 kg de arroz da A para a B. Os dois históricos mostram o movimento, e o tablet da B só tem a equipa da B.

### Fase 10 — Vendas a partir do SAF-T
*Depende de: Fase 9 (NIF e séries da casa).*
**Estado:** 🟡 Código completo, testado (`tests/test_vendas.py`, 28 testes) e visto no browser com o `demo`, que importa um SAF-T sintético em cada casa. Faltam o ficheiro real do cliente de teste e ver as vendas por serviço no browser.

O gerente carrega o ficheiro SAF-T (PT) de faturação que o POS exporta, e o Opero Rest passa a saber o que se vendeu, quando e por quanto.
- **Só leitura:** não mexe no stock (isso é a Fase 14) e não emite nem altera documentos fiscais.
- **Qualquer POS:** funciona com qualquer POS certificado pela AT, e não só com a Zone Soft.
- **A API da Zone Soft fica para depois:** não tem documentação pública, e o acesso faz-se pelo revendedor (secção 10).

- [x] Vendas → Importar, para o Admin e o Gerente (`sales/views.py::ImportView`).
  - Aceita o XML do SAF-T (PT) 1.04_01, também dentro de um .zip com um só XML.
  - O ficheiro lê-se em streaming (`iterparse`) com `defusedxml`, porque um mês pode ter dezenas de MB e o XML vem de outro programa (`sales/saft.py`). Recusa DTDs e entidades. Cada documento larga-se depois de lido: um ficheiro de 30 MB (seis meses, 13 mil documentos) lê-se em 4 segundos.
  - Limites: 100 MB no carregamento e 300 MB de XML depois de descomprimido.
- [x] Antes de gravar, valida-se:
  - o NIF do cabeçalho (`TaxRegistrationNumber`) tem de ser o da casa. Um ficheiro de outra empresa é recusado, e a mensagem mostra o NIF que trazia. Uma casa sem NIF não importa;
  - a versão (`AuditFileVersion` 1.04) e o período (`StartDate`, `EndDate`);
  - o programa que o gerou (`ProductID`, `SoftwareCertificateNumber`), que fica guardado para referência;
  - que há `SalesInvoices`: um SAF-T de contabilidade é recusado.
  - Os totais de controlo (`TotalDebit`, `TotalCredit`) comparam-se com as linhas lidas. Se não batem, a importação fica assinalada, mas não é recusada (ver Notas de desvio).
- [x] Documentos:
  - contam só os de `SalesInvoices` (FT, FS, FR, NC, ND);
  - ignoram-se `WorkingDocuments` (consultas de mesa) e `Payments`, para a mesma venda não contar duas vezes;
  - os anulados (`InvoiceStatus` A) não contam, e os já faturados noutro documento (F) também não;
  - as notas de crédito abatem: os totais e as linhas ficam com sinal negativo.
- [x] Várias casas com o mesmo NIF distinguem-se pela série dos documentos (secção 12). Cada casa indica as suas séries nas regras de vendas. Se outra casa tem o mesmo NIF e esta não tem séries, a importação é recusada, para as vendas não contarem nas duas. Os documentos de outras séries contam-se e mostram-se na importação.
- [x] A hora da venda é o `SystemEntryDate`. Dá as vendas por hora.
- [x] O dia de serviço tem uma hora de corte por casa (5h por omissão, entre 0 e 11). Assim, um jantar que fecha à 1h conta no dia em que começou. Calcula-se na hora local do ficheiro.
- [x] Modelo (`sales/models.py`):
  - `SalesImport`: casa, período, hash do ficheiro, programa, quem e quando, e as contagens (novos, com estado alterado, já importados, de outras séries);
  - `SalesDocument`: casa, número (`InvoiceNo`, único por casa), série, tipo, estado, data e hora, dia de serviço, totais sem e com IVA, `SourceID`;
  - `SalesLine`: produto e descrição, quantidade, unidade, preço unitário, valor sem IVA e taxa de IVA;
  - `PosProduct`: código do POS, descrição, família (`ProductGroup`), último preço, por casa. Vem de `MasterFiles/Product`;
  - `SalesSettings`, por casa: hora de corte, séries e custo médio por hora (Vendas → Regras, só o Admin; também em Configuração).
- [x] Importar o mesmo período duas vezes não duplica nada, porque os documentos se identificam pelo número.
  - O mesmo ficheiro (o mesmo hash, com ou sem .zip) é recusado com «Este ficheiro já foi importado a … Nada mudou».
  - Um ficheiro que se sobrepõe a outro já importado só acrescenta os documentos novos.
  - Também atualiza o estado dos que mudaram, como uma fatura anulada depois.
- [x] Dados pessoais:
  - do cliente final (`MasterFiles/Customer` e os dados do cliente nos documentos) não se guarda nada: nem se leem;
  - o ficheiro original também não fica guardado: guarda-se só o hash, para reconhecer um ficheiro repetido.
- [x] Ecrã Vendas (`templates/manage/sales/vendas.html`):
  - vendas por dia (com barra), por hora (mapa da semana a começar na hora de corte), por produto (os 20 primeiros) e por família;
  - total sem IVA, número de documentos e ticket médio;
  - comparação com o período anterior. Um período que ainda não está todo importado, como o mês corrente, compara-se só com os mesmos dias do anterior;
  - por mês, com setas, ou por um intervalo de datas.
- [x] Vendas ao lado do ponto: vendas por hora trabalhada, por dia e por serviço. Na semana em planeamento, usam-se as horas previstas nos turnos.
  - Feito: por dia e no total do período. As horas são as do ponto, sem pausas não pagas nem registos por resolver; num dia sem ponto, as dos turnos publicados, assinaladas «prev.».
  - Feito: o custo médio por hora opcional dá o custo de pessoal estimado em percentagem das vendas. Não há salários, porque o docx exclui o cálculo salarial.
  - Feito: por serviço (almoço e jantar), pela hora de mudança de cada casa (`SalesSettings.service_change_hour`, 17h por omissão, entre 12 e 23; decidido a 2026-10-27). As vendas contam pela hora do documento: da hora de corte à de mudança é almoço, o resto é jantar, incluindo depois da meia-noite. As horas do ponto e dos turnos cortam-se na mesma hora, e as pausas não pagas também. Cartão «Por serviço» no ecrã Vendas e uma segunda folha no Excel das vendas por dia.
- [x] O dashboard avisa quando o último dia importado tem mais de 7 dias, e leva a Importar. O painel do grupo tem as vendas do mês de cada casa e o último dia importado.
- [x] Exportação CSV das vendas por dia (com as horas) e por produto, com `;`, BOM e vírgula decimal, como a do mês.
- [ ] Validar com um ficheiro real do cliente de teste, sem o pôr no repositório. Nos testes e no `demo` usa-se um SAF-T sintético (`sales/sintetico.py`). Confirmar com o cliente:
  - se o POS exporta um período à escolha (um dia, uma semana) ou só o mês;
  - como numera as séries;
  - se os totais de controlo batem (o aviso da importação) e se o total do mês bate com o relatório do POS;
  - se usa o estado F e em que documentos.

*Aceitação:* o gerente carrega o SAF-T de um mês do cliente de teste.
- O total do mês sem IVA é igual, ao cêntimo, ao do relatório do POS.
- Aparecem as vendas por hora, os produtos mais vendidos e as vendas por hora trabalhada de cada dia.
- Carregar o mesmo ficheiro outra vez não muda nada.

### Fase 11 — Fornecedores e compras
*Estava na V1.1. Depende de: Fase 9 (os fornecedores são do grupo).*
**Estado:** 🟡 Código completo, testado (`tests/test_compras.py`, 21 testes, com o critério de aceitação) e visto no browser com o `demo`. Âmbito aprovado pelo TM a 2026-10-27. Falta o uso com um fornecedor real.

App `purchasing`, em Compras no rail, para o Admin, o Gerente e o Responsável de stock. Tem quatro separadores: Lista de compras, Encomendas, Receções e Fornecedores.

- [x] `Supplier`, do grupo: nome (único no grupo), NIF, pessoa de contacto, telefone, email, dias de entrega, observações e ativo. Um fornecedor com encomendas ou receções arquiva-se; sem histórico, apaga-se.
- [x] Artigos por fornecedor (`SupplierItem`), geridos na página do fornecedor: a referência do fornecedor, o último preço e qual é o fornecedor preferido. Um só preferido por artigo (constraint parcial): marcar outro tira a marca ao anterior. A unidade de compra é a unidade do artigo, porque a conversão de unidades continua fora (docx). O fornecedor é do grupo, mas os artigos que se lhe ligam são os da casa ativa.
- [x] Lista de compras: os artigos ativos no mínimo ou abaixo dele (o mesmo critério do «Stock baixo»), agrupados pelo fornecedor preferido. A quantidade sugerida repõe o mínimo e desconta o que já está encomendado e ainda não chegou, e pode ser alterada. Os artigos sem preferido aparecem no fim, com a escolha do fornecedor. Cada grupo cria o rascunho de uma encomenda.
- [x] Encomenda, com linhas (`PurchaseOrder`, `PurchaseOrderLine`, referência `ENC-n`). Estados: rascunho, enviada, recebida em parte, recebida e cancelada.
  - Em rascunho, as linhas, a entrega pretendida e as observações mudam-se; o preço previsto vem do último preço do fornecedor.
  - Enquanto não houver envio de emails (secção 12), a encomenda imprime-se (folha sem o rail) ou copia-se como texto («- 3 kg · Alface frisada») para mandar por email ou WhatsApp. «Marcar como enviada» é o passo seguinte.
  - Cancela-se em rascunho ou enviada. Uma recebida em parte não se cancela (ver Notas de desvio).
- [x] Receção (`Receipt`, `ReceiptLine`, referência `REC-n`):
  - confirma-se, linha a linha, o que chegou e a que preço, com o número e a data da fatura ou da guia, que é obrigatória e não pode ser no futuro;
  - cada linha recebida gera uma `ENTRADA`, de origem compra (`StockMovement.Origin.COMPRA`, migração `inventory/0003`), pelo `register_movement()`, com a referência «ENC-n · número do documento» (invariantes 1 e 5). O histórico do stock assinala «compra»;
  - tudo numa transação: ou entra a receção inteira, ou nada;
  - uma receção não se apaga (nem na UI nem no admin, e as linhas protegem-na); um erro corrige-se com um ajuste;
  - há também receção sem encomenda, para quando o fornecedor aparece sem aviso: oito linhas com artigo, quantidade e preço;
  - pede-se uma confirmação antes de registar, porque mexe no stock (secção 9).
- [x] O preço da última receção passa a ser o `reference_cost` do artigo e o último preço do fornecedor. Uma linha sem preço não mexe no custo. O preço médio ponderado continua fora.
- [x] Histórico de preços por artigo e fornecedor: «Preços» na lista do stock, com os fornecedores do artigo e as receções.
- [x] Exportação das compras por fornecedor e por mês: Receções mostra o mês (pela data da fatura ou guia) com o total por fornecedor, e exporta as linhas em CSV (`;`, BOM, vírgula decimal).

*Aceitação:* o responsável de stock abre a lista de compras e faz a encomenda ao fornecedor de frescos. Recebe-a com uma linha a menos.
- O stock e o custo dos artigos mudam.
- A encomenda fica «recebida em parte».

### Fase 12 — Consumos internos
*Estava na V1.1. Depende de: Fase 9. Os consumos de pratos dependem da Fase 13.*
**Estado:** 🟡 Código completo, testado (`tests/test_consumos.py`, 13 testes, com o critério de aceitação) e visto no browser com o `demo`. Faltam o consumo de pratos, que depende das fichas técnicas, e a resposta do contabilista sobre o mapa.

Em `inventory` (`models.py`, `consumption.py`, `consumption_views.py`), em Stock → Consumos.

- [~] Registo de um consumo interno (`InternalConsumption`, com linhas `ConsumptionLine`, referência `CI-n`):
  - quem consumiu: um trabalhador da casa, ou a casa, para ofertas, provas e o dono. Uma refeição do pessoal é sempre de um trabalhador;
  - o quê: um ou mais artigos, até seis por registo. **Por fazer:** o prato com ficha técnica, depois da Fase 13;
  - a quantidade, o dia (não no futuro), o motivo (refeição do pessoal, oferta, prova, dono) e uma observação.
  - Cada linha gera uma `SAIDA`, de origem consumo interno (`StockMovement.Origin.CONSUMO`, migração `inventory/0004`), pelo `register_movement()`. Tudo numa transação.
- [x] Quem regista: o Admin, o Gerente e o Responsável de stock. O colaborador vê os seus consumos na app («Os meus consumos», por mês, com o valor) e nunca vê os dos outros (regra do docx, secção 7).
- [x] Valor ao custo de referência do momento. Fica guardado na linha e não se recalcula quando o custo muda. Um artigo sem custo sai do stock na mesma e fica «sem custo» no mapa.
- [x] Limite opcional de refeições por turno, para toda a casa (`ConsumptionSettings`, em Configuração, só o Admin). Os turnos do dia são os registos de ponto ou, sem ponto, os turnos publicados. Passar o limite não bloqueia: o consumo fica assinalado e o gerente vê um aviso que diz porquê.
- [x] Mapa mensal por pessoa (refeições, outros consumos, valor ao custo), com a exportação em CSV para o contabilista: uma linha por artigo e os totais de cada pessoa. O tratamento das refeições em espécie fica por confirmar com ele (secção 12).
- [x] Um consumo não se apaga. Anula-se, com motivo: uma `ENTRADA` da mesma origem repõe o stock, e o consumo deixa de contar no mapa (ver Notas de desvio).

*Aceitação:* o gerente regista o consumo de dois trabalhadores, um café e uma água cada.
- O stock desce.
- Cada um vê o seu consumo na app.
- O mapa do mês mostra o valor por pessoa.

### Fase 13 — Fichas técnicas
*Estava no Futuro. Depende de: Fase 9 (as fichas são do grupo). A ligação ao POS depende da Fase 10.*
**Estado:** 🟡 Código completo, testado (`tests/test_fichas.py`, 28 testes, com o critério de aceitação) e visto no browser com o `demo`, só pelo texto das páginas: as capturas de ecrã falharam. Âmbito aprovado pelo TM a 2026-10-27, e o catálogo de artigos ficou por casa (secção 12). Falta a revisão visual.

App `recipes`, em Fichas no rail, para o Admin, o Gerente e o Responsável de stock. Dois separadores: Fichas e Produtos do POS sem ficha.

- [x] `Recipe`, do grupo: nome (único no grupo), tipo (prato, bebida ou preparação), preço de venda de referência sem IVA e ativa. Uma ficha arquiva-se e não se apaga. Uma preparação que entra numa ficha ativa não se arquiva, e uma preparação usada noutra ficha não muda de tipo.
- [x] Linhas (`RecipeLine`): o artigo e a quantidade limpa, na unidade do artigo (sem conversão de unidades), com uma percentagem de quebra opcional. A quantidade bruta, que sai do stock, é a limpa a dividir por (1 − quebra): com 20 %, 200 g limpos gastam 250 g. O número de doses e as notas de preparação são da versão.
  - As quantidades são as da receita inteira, que dá o número de doses. Num prato é uma dose; num molho podem ser dez (ver Notas de desvio).
  - **O artigo guarda-se pelo nome e pela unidade**, porque as fichas são do grupo e os artigos ainda são de cada casa (ver Notas de desvio). Em cada casa, a linha liga-se ao artigo com o mesmo nome, sem contar maiúsculas, e a mesma unidade. Se um artigo muda de nome e nenhuma outra casa tem o nome antigo, as fichas passam ao nome novo (`recipes/signals.py`).
- [x] Preparações usadas noutras fichas, como um molho, com a quantidade em doses da preparação. Só um nível: uma preparação leva só artigos. Uma ficha não entra nela própria, e só as preparações entram noutras fichas.
- [x] Custo por dose, a partir do `reference_cost` atual dos artigos da casa ativa, e food cost face ao preço de venda sem IVA.
  - O preço é o do produto do POS ligado nesta casa, vendido mais recentemente. Sem ele, conta o preço de referência da ficha, assinalado «ref.».
  - Uma linha sem artigo nesta casa, com outra unidade ou sem custo fica assinalada. O custo passa a ser um mínimo («≥») e o food cost não se mostra. Sem nenhuma linha com custo, aparece «—».
- [x] Ligação ao POS (`RecipeProduct`):
  - cada ficha liga a um ou mais produtos do POS (`PosProduct`) de cada casa. Um produto tem no máximo uma ficha. Uma preparação ou uma ficha arquivada não se ligam;
  - a lista dos produtos do POS sem ficha ordena-se pelas vendas sem IVA dos últimos 90 dias (só os documentos que contam) e diz que parte das vendas está sem ficha. Em cada produto, «Ligar a…» uma ficha que já existe, ou «Criar ficha», que traz o nome do produto e o liga ao guardar. O valor das vendas só aparece ao Admin e ao Gerente; o Resp. stock vê as quantidades e o peso.
- [x] Versões (`RecipeVersion`): guardar uma receita diferente cria uma versão nova, com a data a partir da qual vale (hoje, por omissão). Não pode começar antes da última. Se nada mudou na receita, não se cria versão. As versões antigas não se mudam (nem no admin). `Recipe.version_on(dia)` dá a versão em vigor num dia, para o consumo de um dia passado (Fase 14), e o custo pode calcular-se para esse dia.
- [x] Ficha imprimível para a cozinha, sem preços, por dose e para N doses, com as quantidades limpa e bruta.
- [ ] O consumo de pratos na Fase 12 (registar um prato com ficha, que sai do stock artigo a artigo).
- [ ] Fora desta fase: os alergénios e a informação nutricional (secção 10).

*Aceitação:* o gerente cria a ficha do «Bitoque» (bife, ovo, batata e arroz) e liga-a ao código do POS. Depois vê o custo por dose e o food cost face ao preço de venda que vem do SAF-T.
- Feito em `test_fichas.py::TestAceitacao`, pelos ecrãs, com um SAF-T importado: 2,67 € por dose e 29,9 % de food cost a 8,94 €.

### Fase 14 — Stock atualizado pelas vendas
*Estava no Futuro. Depende de: Fases 10 e 13. Decidido pelo TM a 2026-10-27: faz-se antes do piloto e fica desligada nele (secção 12).*
**Estado:** 🟡 Código completo e testado (`tests/test_stock_vendas.py`, 23 testes, com o critério de aceitação). Falta vê-la no browser e validá-la com o SAF-T real e fichas reais.

Em `sales/stock.py` (o abate) e `inventory/counts.py` (o teórico contra real).

- [x] Ao importar as vendas, cada linha com ficha técnica dá um consumo teórico.
  - É a versão da ficha em vigor no dia de serviço (`version_on`), com a quantidade bruta (com a quebra), dividida pelas doses da receita e multiplicada pelas vendidas. As preparações desdobram-se nos seus artigos, a um nível.
  - Por casa, por dia de serviço e por artigo, gera-se uma `SAIDA` de origem venda (`StockMovement.Origin.VENDA`), pelo `register_movement()`, com a referência «SAF-T n» da importação e a data do fim do dia de serviço (à hora de corte do dia seguinte).
  - É um movimento por artigo e por dia, e não um por linha de venda, que seriam milhares por mês.
  - Tudo na transação da importação: ou entram as vendas e o stock, ou nada.
- [x] Um dia já aplicado não se aplica duas vezes. `SaleStockMovement` guarda o que cada dia já tirou de cada artigo. Aplicar um dia calcula o teórico de agora e só lança a diferença.
  - Se uma importação nova muda as vendas de um dia já aplicado (uma fatura anulada, uma nota de crédito), a diferença entra como um movimento novo, «(acerto)», `SAIDA` ou `ENTRADA`.
  - O movimento antigo nunca se edita (invariante 2).
- [x] Stock negativo (decidido a 2026-10-27, secção 12):
  - só os movimentos de origem venda podem levar o stock abaixo de zero;
  - o artigo fica assinalado «Stock negativo, contar» na lista do stock e na folha de contagem, com um filtro e um contador;
  - a contagem seguinte corrige com um ajuste.
- [x] Os produtos vendidos sem ficha não mexem no stock. Vendas → Stock mostra, para os últimos 30 dias, o que ficou por abater e porquê: produto sem ficha, ficha sem versão nesse dia, linha sem artigo nesta casa (catálogo por casa) ou com outra unidade. A lista dos produtos sem ficha com o seu peso nas vendas já existia (Fichas → Produtos do POS sem ficha). Depois de corrigir uma ficha ou um artigo, «Acertar o stock» volta a aplicar os dias desde o início e lança só a diferença: importar outra vez o mesmo ficheiro é recusado, por isso não serve para isso.
- [x] Contagem física (`StockCount`, `inventory.services.register_count()`): Stock → Contagens → Contar, uma folha com os artigos da casa. Só os preenchidos contam; a diferença para o registado entra como um ajuste de origem contagem (`StockMovement.Origin.CONTAGEM`). Uma contagem igual ao registado fica guardada sem movimento. Pede confirmação antes de gravar (secção 9).
- [x] Teórico contra real: Stock → Contagens mostra as contagens do mês, cada uma comparada com a anterior do mesmo artigo, em quantidade e em valor.
  - O consumo esperado vem das vendas, dos consumos internos e das quebras registadas (as saídas manuais).
  - O real é o esperado mais o que faltou na contagem. A diferença vem em quantidade, em percentagem do esperado e ao custo de referência.
  - É o relatório que mostra o desperdício, as porções mal servidas e as fichas erradas.
- [x] Liga-se e desliga-se por casa, nas regras de vendas (só o Admin), com o dia a partir do qual conta. Ao ligar, ou ao mudar o dia, os dias já importados desde esse dia aplicam-se logo. Desligar não devolve o que já saiu.

*Aceitação:* importa-se um dia com 40 bitoques.
- O stock de bife desce 40 × 180 g, num só movimento com a referência da importação.
- Voltar a importar o mesmo ficheiro não mexe no stock.
- Uma nota de crédito de 2 bitoques, importada depois, devolve 360 g.

### Fase 15 — Extração e análise de dados
*Depende de: as fases cujos dados analisa. Pode avançar por partes, à medida que cada uma fica pronta.*
**Estado:** 🟡 Código completo e testado: a Análise (`tests/test_analise.py`, 8 testes, com o critério de aceitação), a exportação das listas (`tests/test_exportacoes.py`, 13 testes), os relatórios de stock e de compras (`tests/test_analise_stock_compras.py`, 12 testes) e os de pessoas (`tests/test_analise_pessoas.py`, 6 testes). Os ecrãs só foram vistos em capturas do Chrome headless. Falta decidir os agregados diários com o SAF-T real.

- [x] Exportação de todas as listas, com os mesmos filtros do ecrã, em CSV (`;` e BOM, como a do mês) e em Excel (`openpyxl`). As listas são: artigos e stock, movimentos, ponto, ausências, turnos, compras, consumos e vendas.
  - Feito: `core/exports.py` (`Tabela`, `csv_response`, `xlsx_response`, com os números como números no Excel e o formato de cada coluna ou linha), usado pela Análise. `openpyxl` entrou em `requirements.txt`.
  - Feito: cada lista tem «Exportar CSV · Excel», com os filtros do ecrã e só a casa ativa (`{% exportar %}` e `url_exportar` em `core/templatetags/interface.py`):
    - stock (pesquisa, categoria, stock baixo, stock negativo), com o valor ao custo de referência;
    - movimentos (artigo, de, até), todos e não só os 200 do ecrã, com a quantidade com sinal;
    - ponto: os registos do mês do dia à vista, da casa onde se picou;
    - ausências: os pendentes e o histórico, com os filtros de trabalhador e estado;
    - turnos: a semana do planeador, com o filtro da área, rascunhos e folgas incluídos;
    - encomendas (filtro do estado), com as linhas numa segunda folha no Excel;
    - consumos do mês (filtro da pessoa), uma linha por artigo, e o mapa do mês numa segunda folha no Excel;
    - receções e vendas por dia e por produto: as exportações CSV que já existiam ganharam o Excel.
  - Nas listas que filtram por HTMX (stock e movimentos), os links ficam dentro do fragmento que se atualiza, para levarem os filtros de agora.
  - Os CSV que já existiam para o contabilista (mês de ponto, mapa de consumos, receções, vendas) mantêm o formato e o endereço (`exportar=1`, `dias`, `produtos`).
- [x] Relatórios de stock (vinham da V1.1): artigos mais movimentados, histórico de ajustes e valor do stock por categoria e por casa. Análise → Stock (`analytics/stock_reports.py`):
  - o valor do stock por categoria e por casa é o de agora, ao custo de referência; um stock negativo e um artigo sem custo ficam fora da conta, e os sem custo contam-se à parte;
  - os 20 artigos com mais movimentos no período, com as entradas, as vendas, os consumos, as quebras (saídas à mão), as transferências com sinal e os ajustes, e o valor das saídas;
  - os ajustes do período (contagens e à mão), com o valor e o total das faltas e das sobras.
  - O Excel tem uma folha com o valor e, por casa, os mais movimentados e os ajustes.
- [x] Relatórios de pessoas: presenças e ausências por mês, horas por área, atrasos e faltas de marcação face aos turnos. Análise → Pessoas (`analytics/people_reports.py`), só o Admin e o Gerente:
  - por trabalhador: dias trabalhados, horas, horas previstas e a diferença, atrasos (com os minutos), saídas antes da hora, faltas de marcação, registos por resolver e dias de ausência;
  - horas trabalhadas e previstas por área; ausências aprovadas por tipo; presenças e ausências por mês, quando o período tem mais de um;
  - a lista dos atrasos e faltas de marcação, com o turno previsto e a ligação ao ponto desse dia.
  - As horas e os desvios contam os registos e os turnos publicados da casa escolhida, incluindo quem vem de outra (Fase 9). Os desvios seguem as regras do ponto da equipa (tolerância de `SHIFT_TOLERANCE_MINUTES`). As ausências são da casa principal e contam os dias como o pedido (`count_days`), só os do período quando o pedido o atravessa.
- [x] Relatórios de compras: por fornecedor, por artigo e evolução dos preços. Análise → Compras, pelas receções com preço e pela data da fatura ou guia, como em Receções; por omissão, os últimos seis meses:
  - por fornecedor, com uma coluna por casa, o total, as receções e o peso;
  - por artigo, juntando as casas pelo nome e pela unidade (catálogo por casa): quantidade, total, preço médio, mínimo, máximo, último e variação do primeiro ao último preço;
  - a evolução do preço de um artigo, num gráfico de linhas com um ponto por receção (data, preço e fornecedor na dica). Começa no artigo em que mais se gastou.
- [x] Relatórios de vendas e margem: vendas por produto com o food cost teórico, margem por prato, vendas por hora trabalhada e custo de pessoal estimado em percentagem das vendas (`analytics/reports.py`).
  - O food cost é teórico: o custo da versão da ficha em vigor no último dia do período, ao custo de referência atual dos artigos de cada casa, face às vendas sem IVA dos produtos com ficha e custo completo. A cobertura diz que parte das vendas entrou na conta.
  - As vendas, as horas, as vendas por hora e o custo de pessoal vêm de `sales.reports.por_dia`, o mesmo do ecrã Vendas; os consumos, das linhas do mapa do mês.
- [x] Comparação entre casas, só para o Admin do grupo: escolhe as casas onde é Admin ou Gerente. Os outros veem só a casa ativa, mesmo que peçam outra no endereço.
- [x] Gráficos simples, de barras e de linhas, em SVG gerado no servidor. Sem biblioteca de BI e sem Node. Em `core/templatetags/graficos.py`: as barras das vendas por dia, um gráfico por casa, e a linha da evolução do preço, com a dica de cada ponto. Uma série por gráfico, por isso sem legenda; os números estão na tabela ao lado e na exportação.
- [x] Em todos os relatórios escolhem-se o período e a casa. As datas são na hora local, e os totais batem com os ecrãs de cada módulo. Feito na Análise: o mês com setas ou um intervalo de datas até 366 dias, e as casas; o teste de aceitação compara com as vendas, as horas e o mapa de consumos.
- [x] Acesso conforme a matriz da secção 7. Os relatórios com dados de pessoas ficam só para o Admin e o Gerente. O resumo e as Pessoas são só do Admin e do Gerente; o Resp. stock vê a Análise no rail e vai direto para o Stock e as Compras, sem os outros separadores. O Admin do grupo compara casas em todos.
- [ ] Agregados diários das vendas, calculados na importação. Assim, os relatórios não somam meses inteiros de linhas a cada pedido. Ainda não fazem falta: com o `demo` (dois meses e duas casas), a Análise soma no SQL e responde depressa. Medir com o SAF-T real antes de os fazer.
- [ ] Fora desta fase: BI externo, previsões e relatórios financeiros (secção 10).

*Aceitação:* o dono do grupo abre «Análise», escolhe outubro e as duas casas.
- Vê, lado a lado, as vendas, as horas trabalhadas, as vendas por hora trabalhada, o food cost teórico e os consumos internos.
- Exporta a tabela para Excel, e os totais batem com os de cada módulo.
