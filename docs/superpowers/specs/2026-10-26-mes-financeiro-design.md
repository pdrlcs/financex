# Mês financeiro configurável (ciclo dia D → dia D-1)

**Data:** 2026-10-26
**Branch:** feat/btc-cdi-gastos-fixos

## Por quê

O cartão do usuário vence dia 25. Na prática o mês financeiro dele vai do dia
25 ao dia 24 do mês seguinte: quando paga a fatura, já começa a gastar "o mês
seguinte". Como o app inteiro usa o mês-calendário (1 → fim do mês), gastos que
pertencem ao próximo ciclo pesam no mês atual e distorcem dashboard, orçamentos
e gastos fixos.

## Objetivo

Um **dia de início do mês financeiro** (D) configurável e global. Todo
conceito de "mês" do app passa a ser o ciclo definido por D.

### Regra do ciclo (decidida com o usuário)

- O ciclo leva o nome do **mês em que termina**.
- Com D = 25, "Novembro de 2026" = **25/10/2026 a 24/11/2026**.
- Com D = 1, o ciclo é exatamente o mês-calendário (comportamento atual).
- D é limitado a **1..28** (sempre existe em todo mês).
- Em 26/10/2026, com D = 25, o "mês atual" do app é **Novembro de 2026**.

Fórmula de referência (data `d` → ciclo):

```
ciclo(d) = mês( d − (D−1) dias ) + (1 mês se D > 1, senão 0)
range(ano, mês) = D > 1 ? [D/(mês−1), (D−1)/mês] : [1/mês, último/mês]
```

Em SQL (Postgres), o rótulo de ciclo de uma transação pode ser
`date_trunc('month', date - (D-1)) + (CASE WHEN D > 1 THEN interval '1 month' ELSE interval '0' END)`.

### Efeito no histórico (aceito pelo usuário)

A regra se aplica retroativamente. Transações entre o dia D e o fim de um mês
passam a contar no ciclo seguinte. Ex.: um gasto fixo pago em 26/09 "para
setembro" aparecerá como pago em **Outubro**, e Setembro como pendente. Não há
migração de dados para "corrigir" isso.

**Atualização (2026-10-26, pontos menores):** pagamentos de gasto fixo passaram
a guardar o ciclo que quitam (`transacao.gasto_fixo_year/month`), definido ao
marcar pago. O exemplo acima deixa de valer para gastos fixos: o pagamento de
26/09 continua quitando Setembro mesmo após mudar D, e um pagamento atrasado
(data fora do ciclo) quita o ciclo escolhido. Os pagamentos existentes foram
preenchidos com o ciclo em que caíam no D vigente na migração. Gráficos e
orçamentos seguem reagrupando pela data.

## Não-objetivos

- Ciclo por cartão/conta, data de fechamento, competência de fatura (opção
  descartada por ora).
- Mudar a data das transações. A `date` continua sendo a data real do
  lançamento; só a forma de agrupar muda.

## O que muda

### Configuração (backend)

- Não existe hoje tabela de preferências. Criar uma (migration Alembic) com o
  campo do dia de início, valor inicial **1** *(chamada minha: preserva o
  comportamento atual e os testes existentes; o usuário define 25 uma vez na
  tela)*. Forma da tabela (linha única vs chave/valor) fica com o builder.
- Endpoints para ler e alterar (ex.: `GET/PUT /configs/preferencias`).
  Validação 1..28.
- Um helper único de ciclo no backend (data → ciclo, (ano, mês) → range,
  "ciclo de hoje") usado por todos os pontos abaixo. Nada de reimplementar a
  conta em cada query.

### Export/import JSON (pedido explícito do usuário)

- `GET /configs/export` inclui o dia de início (ex.:
  `"mes_financeiro_inicio_dia": 25`).
- `POST /configs/import` aceita o campo como **opcional**: presente → aplica
  (validado 1..28); ausente → mantém o valor atual. JSONs antigos continuam
  importando.
- O retorno do import informa se o campo foi aplicado; a tela de
  import/export mostra isso junto do resumo existente.

### Dashboard / seletor de período (`frontend/src/hooks/usePeriod.ts`)

- Os presets passam a ser em ciclos:
  - **Mês atual** → ciclo de hoje. Label "Novembro de 2026", sub "25/10 – 24/11/2026".
  - **Mês anterior** → ciclo anterior.
  - **3m / 6m** → do início do ciclo de N−1 ciclos atrás até o fim do ciclo atual.
  - **Ano de AAAA** → ciclos Janeiro..Dezembro de AAAA (com D = 25:
    25/12/(AAAA−1) a 24/12/AAAA).
- O frontend precisa do D antes de calcular ranges (buscar das preferências;
  enquanto carrega, não disparar os gráficos com range errado).
- `refYearMonth` (`features/dashboard/tab-helpers.ts`) devolve o ciclo do fim
  do range, não o mês-calendário.

### Gráficos (`backend/app/graphs/queries.py`, `routers/graphs.py`)

- Defaults sem `date_from/date_to` (`_defaults()`) → ciclo de hoje.
- Agrupamento `granularity="month"` (`por_mes`, `por_tag_temporal`,
  `investimentos_aporte`, `investimentos_acumulado`, previsões que agrupam por
  mês) → agrupa por ciclo, com rótulo do ciclo (`Nov/26`). `week`, `day` e
  `year` não mudam *(chamada minha: "year" segue ano-calendário pelo
  `date_trunc`; só o preset "Ano" do seletor usa ciclos)*.
- `burndown` e `previsao_run_rate`: o "mês corrente" vira o ciclo corrente;
  "dia do mês" vira "dia do ciclo" (1 = dia D), e dias no mês = dias no ciclo.
  O histórico do burndown compara ciclos passados.
- `previsao_sazonalidade` (por mês do ano) → por ciclo.
- `orcamento_realizado/progresso/alerta_estouro` (year, month) → range do ciclo.
- Comparação com o período anterior (`variacao_tags` no backend,
  `previousRange` em `hooks/useGraph.ts` para os deltas dos KPIs): hoje
  detecta "mês-calendário completo" e compara com o mês anterior. Passa a
  detectar "ciclo completo" e comparar com o ciclo anterior, nos dois lados
  *(chamada minha)*.
- "Ano atual" (preset "Ano" e `previsao_sazonalidade`) = ano do **ciclo de
  hoje**. Entre 25 e 31/12 com D = 25, isso já é o ano seguinte, coerente com
  "Mês atual" ser Janeiro *(chamada minha)*.
- **Não mudam:** heatmap (calendário de dias, segue em meses-calendário),
  `por_dia_mes` (padrão por dia do calendário 1..31), `por_dia_semana`,
  `por_metodo`, `por_conta`, `resumo`/`por_tag` (já recebem range).

### Orçamentos e gastos fixos

- `(year, month)` de orçamentos e gastos fixos passa a significar o ciclo.
  `start_year/start_month` mantêm o significado ("a partir do ciclo X").
- `gastos_fixos._transacao_do_mes` → busca pagamento dentro do range do ciclo
  (hoje usa `extract(year/month)`).
- Tela de Orçamentos (`features/orcamentos/orcamentos.tsx`): mês inicial
  selecionado = ciclo de hoje (Novembro em 26/10), e mostrar o range do ciclo
  junto ao nome (ex.: "Novembro de 2026 · 25/10 – 24/11").
- Diálogo "marcar pago" (`marcar-pago-dialog.tsx`): a data sugerida a partir
  de `due_day` precisa cair dentro do ciclo. Com D = 25 e `due_day` = 28, em
  Novembro a sugestão é 28/10; com `due_day` = 10, 10/11. `due_day` 29..31
  que não existe no mês resultante cai no último dia daquele mês (ex.: 30 →
  28/02) *(chamada minha)*. O backend continua sem validar que a data do
  pagamento cai no ciclo, como hoje, para permitir registrar pagamento
  atrasado *(chamada minha)*.

### Tela de configurações (`features/configuracoes/configuracoes.tsx`)

- Novo card "Mês financeiro": campo do dia de início (1..28) com uma prévia
  ("Novembro de 2026 = 25/10 – 24/11") e explicação curta de que o ciclo leva o
  nome do mês em que termina.
- Ao salvar, invalidar as queries que dependem de mês (graphs, orçamentos,
  gastos fixos).

## Testes

- Helper de ciclo: D = 1 (igual ao calendário), D = 25 (virada de ano:
  25/12/2025 pertence a Janeiro/2026), D = 28 com fevereiro.
- Import com e sem o campo; valor inválido (0, 29) rejeitado.
- Gastos fixos: pagamento em 26/10 conta em Novembro com D = 25.
- Gráficos mensais agrupando por ciclo com D = 25; testes existentes seguem
  passando com D = 1.

## Fica com o builder

- Forma da tabela de preferências e nome exato dos endpoints/campo.
- Onde mora o cálculo de ciclo no frontend (provavelmente um util em `lib/`
  reutilizado por `usePeriod`, Orçamentos e o diálogo de pagamento).
- Se o backend recebe D por parâmetro ou lê do banco em cada request (ler do
  banco é o esperado: o backend é a fonte da verdade).
