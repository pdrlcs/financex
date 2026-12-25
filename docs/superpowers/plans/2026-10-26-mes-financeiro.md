# Mês financeiro configurável — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um dia de início D (1..28) configurável faz todo "mês" do app virar o ciclo D/(M−1) → (D−1)/M, nomeado pelo mês em que termina.

**Architecture:** Uma tabela `preferencias` de linha única guarda D. Um módulo de ciclo no backend (`app/services/ciclo.py`) e um espelho no frontend (`src/lib/ciclo.ts`) concentram toda a aritmética; queries, routers e telas só chamam esses helpers. O backend lê D do banco a cada request; o frontend busca D uma vez (react-query) e o shell só renderiza as páginas depois disso.

**Tech Stack:** FastAPI + SQLAlchemy 2 + Alembic + Postgres + pytest (backend); React 18 + TS + react-query + date-fns + vitest (novo, devDependency) (frontend).

**Spec:** `docs/superpowers/specs/2026-10-26-mes-financeiro-design.md`

## Global Constraints

- D ∈ **1..28**; valor inicial **1** (comportamento atual).
- Ciclo nomeado pelo **mês em que termina**: D = 25 → "Novembro de 2026" = 25/10/2026–24/11/2026.
- D = 1 ⇒ ciclo = mês-calendário (todos os testes existentes continuam passando sem alteração).
- `Transacao.date` nunca é alterada; só o agrupamento muda. Sem migração de dados históricos.
- Export/import: campo `mes_inicio_dia` **opcional** no import; ausente → mantém o valor atual.
- Não mudam: heatmap, `por_dia_mes`, `por_dia_semana`, `por_metodo`, `por_conta`, granularidades `week`/`day`/`year`.
- Backend não valida se a data de pagamento de gasto fixo cai no ciclo.
- Testes backend: `docker compose exec backend pytest` (ver `docs/tests/TESTES.md`).

## Review Focus

1. **Virada de ano com D > 1** (25..31/12): ciclo atual é Janeiro do ano seguinte; preset "Ano" e sazonalidade usam esse ano. → testes em Task 1 (`ciclo_de(2025-12-25)`) e Task 5 (`anoAtual`).
2. **Fevereiro com D = 28 e D = 1**: ranges sem dia inexistente. → Task 1 e Task 5.
3. **Import com `mes_inicio_dia` fora de 1..28** deve ser 422 sem aplicar nada do resto. → Task 2.
4. **Frontend antes de D carregar**: nenhum gráfico pode disparar com range de calendário e depois "pular". → Task 5, gate no shell.
5. **`due_day` 29..31 / ≥ D no diálogo "marcar pago"**: a data sugerida cai no mês certo do ciclo e existe. → Task 6 (`dataSugerida`).

---

### Task 1: Preferência + helper de ciclo (backend)

**Files:**
- Modify: `backend/app/models.py` (nova classe ao fim)
- Create: `backend/migrates/versions/b7e2c9d1f0a3_preferencias_mes_inicio_dia.py` (down_revision `a1b2c3d4e5f6`)
- Create: `backend/app/services/ciclo.py`
- Modify: `backend/app/routers/configs.py` (rotas de preferências)
- Test: `backend/tests/test_ciclo.py`, `backend/tests/test_preferencias.py`

**Interfaces:**
- Produces (`app/models.py`): `class Preferencias(TimestampMixin, Base)`, `__tablename__ = "preferencias"`, `mes_inicio_dia: Mapped[int]` (Integer, not null, default 1).
- Produces (`app/services/ciclo.py`):
  - `get_inicio_dia(db: Session) -> int` — 1 se não houver linha.
  - `set_inicio_dia(db: Session, dia: int) -> None` — upsert da linha única; faz `flush`, **não** faz commit (a rota PUT e o import commitam).
  - `ciclo_de(d: date, inicio_dia: int) -> tuple[int, int]` — (ano, mês) do ciclo.
  - `ciclo_range(year: int, month: int, inicio_dia: int) -> tuple[date, date]` — inclusivo.
  - `ciclo_atual(inicio_dia: int, today: date | None = None) -> tuple[int, int]`
  - `ciclo_anterior(year: int, month: int) -> tuple[int, int]`
  - `ciclo_completo(date_from: date, date_to: date, inicio_dia: int) -> tuple[int, int] | None` — (ano, mês) se o range é exatamente um ciclo.
  - `period_expr(column, granularity: str, inicio_dia: int)` — expressão SQL de agrupamento.
- Produces (HTTP): `GET /configs/preferencias` → `{"mes_inicio_dia": int}`; `PUT /configs/preferencias` body `{"mes_inicio_dia": int}` (Field ge=1, le=28) → mesmo shape.

- [ ] **Step 1: Write failing unit tests** (`tests/test_ciclo.py`, sem banco)

```python
def test_ciclo_de():
    assert ciclo_de(date(2026, 10, 25), 25) == (2026, 11)
    assert ciclo_de(date(2026, 10, 24), 25) == (2026, 10)
    assert ciclo_de(date(2026, 11, 24), 25) == (2026, 11)
    assert ciclo_de(date(2025, 12, 25), 25) == (2026, 1)
    assert ciclo_de(date(2026, 11, 1), 1) == (2026, 11)
    assert ciclo_de(date(2026, 11, 30), 1) == (2026, 11)

def test_ciclo_range():
    assert ciclo_range(2026, 11, 25) == (date(2026, 10, 25), date(2026, 11, 24))
    assert ciclo_range(2026, 1, 25) == (date(2025, 12, 25), date(2026, 1, 24))
    assert ciclo_range(2026, 3, 28) == (date(2026, 2, 28), date(2026, 3, 27))
    assert ciclo_range(2026, 2, 1) == (date(2026, 2, 1), date(2026, 2, 28))

def test_ciclo_atual_e_anterior():
    assert ciclo_atual(25, today=date(2026, 10, 26)) == (2026, 11)
    assert ciclo_atual(25, today=date(2026, 12, 31)) == (2027, 1)
    assert ciclo_anterior(2026, 1) == (2025, 12)

def test_ciclo_completo():
    assert ciclo_completo(date(2026, 10, 25), date(2026, 11, 24), 25) == (2026, 11)
    assert ciclo_completo(date(2026, 10, 1), date(2026, 10, 31), 25) is None
    assert ciclo_completo(date(2026, 10, 1), date(2026, 10, 31), 1) == (2026, 10)
```

- [ ] **Step 2: Write failing API tests** (`tests/test_preferencias.py`)

```python
def test_default_e_1(client):
    assert client.get("/configs/preferencias").json() == {"mes_inicio_dia": 1}

def test_put_atualiza(client):
    r = client.put("/configs/preferencias", json={"mes_inicio_dia": 25})
    assert r.status_code == 200 and r.json() == {"mes_inicio_dia": 25}
    assert client.get("/configs/preferencias").json() == {"mes_inicio_dia": 25}

@pytest.mark.parametrize("v", [0, 29])
def test_put_rejeita_fora_do_intervalo(client, v):
    assert client.put("/configs/preferencias", json={"mes_inicio_dia": v}).status_code == 422
```

- [ ] **Step 3: Run — expect FAIL** (`pytest tests/test_ciclo.py tests/test_preferencias.py -v`: ImportError / 404)

- [ ] **Step 4: Implement model, migration, `ciclo.py`, rotas**

Migration: `create_table("preferencias", ...)` com as colunas do `TimestampMixin` (id, active, created_at, updated_at — igual ao initial) + `mes_inicio_dia` Integer not null server_default `"1"`; em seguida `INSERT` de uma linha com 1. Downgrade: `drop_table`.

`period_expr` — granularity `"month"` vira o rótulo do ciclo (timestamp do dia 1 do mês nomeado, então `_format_period_label` continua gerando `Nov/26`); qualquer outra granularity mantém `func.date_trunc(granularity, column)`:

```python
base = func.date_trunc("month", column - func.make_interval(0, 0, 0, inicio_dia - 1))
return base + func.make_interval(0, 1) if inicio_dia > 1 else base
```

`ciclo_de` segue a mesma regra em Python (subtrai D−1 dias, pega o mês, +1 mês se D > 1).

- [ ] **Step 5: Run — expect PASS**, e a suíte inteira (`pytest`) continua verde.

- [ ] **Step 6: Commit** — `feat(ciclo): preferência mes_inicio_dia e helper de ciclo`

---

### Task 2: `mes_inicio_dia` no export/import JSON

**Files:**
- Modify: `backend/app/routers/configs.py` (`ConfigImportBody`, `export_configs`, `import_configs`)
- Test: `backend/tests/test_configs.py`

**Interfaces:**
- Consumes: `get_inicio_dia`, `set_inicio_dia` (Task 1).
- Produces: export ganha chave top-level `"mes_inicio_dia": int`. `ConfigImportBody.mes_inicio_dia: Optional[int] = Field(default=None, ge=1, le=28)`. Resposta do import ganha `"preferencias": {"mes_inicio_dia_aplicado": bool}`.

- [ ] **Step 1: Failing tests**

```python
def test_export_inclui_mes_inicio_dia(client):
    client.put("/configs/preferencias", json={"mes_inicio_dia": 25})
    assert client.get("/configs/export").json()["mes_inicio_dia"] == 25

def test_import_aplica_mes_inicio_dia(client):
    r = client.post("/configs/import", json={"mes_inicio_dia": 25})
    assert r.json()["preferencias"] == {"mes_inicio_dia_aplicado": True}
    assert client.get("/configs/preferencias").json()["mes_inicio_dia"] == 25

def test_import_sem_campo_mantem_valor(client):
    client.put("/configs/preferencias", json={"mes_inicio_dia": 25})
    r = client.post("/configs/import", json={"tags": []})
    assert r.json()["preferencias"] == {"mes_inicio_dia_aplicado": False}
    assert client.get("/configs/preferencias").json()["mes_inicio_dia"] == 25

def test_import_mes_inicio_dia_invalido_nao_aplica_nada(client):
    r = client.post("/configs/import", json={
        "mes_inicio_dia": 29,
        "tags": [{"name": "X", "type": "despesa", "color": "#000000"}],
    })
    assert r.status_code == 422
    assert all(t["name"] != "X" for t in client.get("/tags").json())
```

- [ ] **Step 2: Run — expect FAIL**
- [ ] **Step 3: Implement** — no import, aplicar `set_inicio_dia` antes do `db.commit()` final (mesma transação do resto).
- [ ] **Step 4: Run — expect PASS** (`pytest tests/test_configs.py -v`)
- [ ] **Step 5: Commit** — `feat(configs): mes_inicio_dia no export/import JSON`

---

### Task 3: Gastos fixos e orçamentos por ciclo

**Files:**
- Modify: `backend/app/routers/gastos_fixos.py` (`_transacao_do_mes`)
- Modify: `backend/app/graphs/queries.py` (`orcamento_realizado`, `orcamento_progresso`, `orcamento_alerta_estouro`)
- Test: `backend/tests/test_gastos_fixos.py`, `backend/tests/test_graphs.py` (ou novo `tests/test_graphs_ciclo.py`)

**Interfaces:**
- Consumes: `get_inicio_dia`, `ciclo_range`, `ciclo_atual` (Task 1).
- Produces: `orcamento_alerta_estouro(db, year, month, exclude_tags=[], today: date | None = None)`. Chaves de resposta inalteradas (`projecao_fim_mes` continua com esse nome).

- [ ] **Step 1: Failing tests** (todos com `PUT /configs/preferencias {"mes_inicio_dia": 25}` antes)

```python
def test_status_pago_conta_no_ciclo(client):
    # gasto fixo start 2026/10, marcar-pago com date 2026-10-26
    assert status(2026, 11)["pago"] is True
    assert status(2026, 10)["pago"] is False

def test_marcar_pago_duplicado_no_mesmo_ciclo_409(client):
    # pagamentos em 2026-10-26 e depois 2026-11-20, ambos year=2026 month=11 → segundo é 409

def test_orcamento_progresso_usa_ciclo(client):
    # orçamento tag Mercado start 2026/11 limit 100; despesas 30 em 2026-10-24 e 40 em 2026-10-25
    itens = client.get("/graphs/orcamento/progresso", params={"year": 2026, "month": 11}).json()["itens"]
    assert itens[0]["realizado"] == 40.0

def test_alerta_estouro_projeta_pelo_dia_do_ciclo(db):
    # D=25, orçamento 100, despesa 20 em 2026-10-25; today=2026-10-26 (dia 2 de 31)
    alertas = queries.orcamento_alerta_estouro(db, 2026, 11, today=date(2026, 10, 26))["alertas"]
    assert alertas[0]["projecao_fim_mes"] == 310.0
```

Use os helpers `make_*` já existentes nos arquivos de teste; o código acima mostra as asserções que importam.

- [ ] **Step 2: Run — expect FAIL**
- [ ] **Step 3: Implement** — `_transacao_do_mes` filtra `Transacao.date` entre `ciclo_range(...)`. Nas três queries de orçamento, `first_of_month/last_of_month` → `ciclo_range`; em `alerta_estouro`, `last_day` → número de dias do ciclo e `dia_atual` → `(today - inicio).days + 1` quando `today` cai no ciclo, senão dias do ciclo.
- [ ] **Step 4: Run — expect PASS**, suíte inteira verde.
- [ ] **Step 5: Commit** — `feat(ciclo): gastos fixos e orçamentos por ciclo`

---

### Task 4: Gráficos por ciclo

**Files:**
- Modify: `backend/app/routers/graphs.py` (`_defaults` → `_defaults(db)`)
- Modify: `backend/app/graphs/queries.py`
- Test: `backend/tests/test_graphs_ciclo.py`

**Interfaces:**
- Consumes: Task 1 inteiro.
- Produces: `burndown(db, exclude_tags=[], today: date | None = None)`, `previsao_run_rate(db, exclude_tags=[], today: date | None = None)`, `previsao_sazonalidade(db, date_from, date_to, exclude_tags=[], today: date | None = None)`. Shapes de resposta inalterados.

Mudanças (cada query lê `inicio_dia = get_inicio_dia(db)` no começo):
- `func.date_trunc(granularity, Transacao.date)` → `period_expr(Transacao.date, granularity, inicio_dia)` em `por_tag_temporal`, `por_mes`, `investimentos_aporte`, `investimentos_acumulado`; `date_trunc("month", …)` → `period_expr(…, "month", …)` em `previsao_media_movel`, `previsao_tendencia`, histórico do `burndown`.
- `_defaults(db)` → `ciclo_range(*ciclo_atual(D), D)`.
- `variacao_tags`: o bloco "mês-calendário completo" vira `ciclo_completo(...)` → range de `ciclo_anterior`.
- `burndown`: eixo = dias do ciclo atual; **labels = número do dia no calendário** (`"25"`, `"26"`, …, `"24"`) *(chamada do plano: mais legível que 1..31 do ciclo)*; média histórica agrupada por índice do dia no ciclo (`(date - inicio_do_ciclo).days + 1`), mantendo a semântica atual de média.
- `previsao_run_rate`: gasto de início do ciclo até hoje; `dia_atual` = índice no ciclo; `dias_no_mes` = dias do ciclo.
- `previsao_sazonalidade`: `current_year` = ano de `ciclo_atual`; para cada ano, soma por mês de ciclo (1..12) no range `ciclo_range(ano, 1)[0]` .. `ciclo_range(ano, 12)[1]`, agrupando por `extract("month", period_expr(...))`.

- [ ] **Step 1: Failing tests** (D = 25 via `PUT /configs/preferencias`)

```python
def test_por_mes_agrupa_por_ciclo(client):
    # despesas 100 em 2026-10-24 e 50 em 2026-10-25
    d = client.get("/graphs/por-mes", params={"date_from": "2026-09-25", "date_to": "2026-11-24"}).json()
    assert d["labels"] == ["Out/26", "Nov/26"]
    assert d["datasets"][1]["data"] == [100.0, 50.0]

def test_variacao_tags_compara_ciclo_anterior(client):
    # Mercado: 80 em 2026-09-25 (ciclo Out), 40 em 2026-10-25 (ciclo Nov)
    d = client.get("/graphs/variacao-tags", params={"date_from": "2026-10-25", "date_to": "2026-11-24"}).json()
    assert d["meta"]["absolutos"]["Mercado"] == {"atual": 40.0, "anterior": 80.0}

def test_burndown_eixo_do_ciclo(db):
    # 10 em 2026-10-25, 5 em 2026-10-26
    d = queries.burndown(db, today=date(2026, 10, 26))
    assert d["labels"][0] == "25" and d["labels"][-1] == "24" and len(d["labels"]) == 31
    assert d["datasets"][0]["data"][:3] == [10.0, 15.0, None]

def test_run_rate_por_ciclo(db):
    d = queries.previsao_run_rate(db, today=date(2026, 10, 26))
    assert d == {"gasto_ate_agora": 15.0, "dia_atual": 2, "dias_no_mes": 31, "projecao_fim_mes": 232.5}

def test_sazonalidade_ano_do_ciclo(db):
    # 70 em 2025-12-26 → Jan/2026
    d = queries.previsao_sazonalidade(db, date(2026,1,1), date(2026,12,31), today=date(2026, 6, 1))
    assert d["datasets"][0]["label"] == "2026" and d["datasets"][0]["data"][0] == 70.0
```

Use a fixture `db` + `set_inicio_dia(db, 25)` nos testes que chamam `queries` direto. A rota da variação é a já existente em `routers/graphs.py`; confirme o path.

- [ ] **Step 2: Run — expect FAIL**
- [ ] **Step 3: Implement** as mudanças listadas acima.
- [ ] **Step 4: Run — expect PASS** + suíte inteira verde (D = 1 nos testes antigos).
- [ ] **Step 5: Commit** — `feat(ciclo): gráficos agrupam por ciclo`

---

### Task 5: Ciclo no frontend — util, preferências, período, KPIs

**Files:**
- Modify: `frontend/package.json` (devDependency `vitest`, script `"test": "vitest run"`)
- Create: `frontend/src/lib/ciclo.ts`, `frontend/src/lib/ciclo.test.ts`
- Create: `frontend/src/hooks/usePreferencias.ts`
- Modify: `frontend/src/types/api.ts`, `frontend/src/hooks/usePeriod.ts`, `frontend/src/hooks/useGraph.ts` (`previousRange`), `frontend/src/features/dashboard/tab-helpers.ts` (`refYearMonth`), `frontend/src/features/dashboard/kpis.tsx`, `frontend/src/features/dashboard/tabs/orcamento.tsx`, `frontend/src/components/layout/shell.tsx`

**Interfaces:**
- Consumes: `GET/PUT /configs/preferencias` (Task 1).
- Produces (`lib/ciclo.ts`, month sempre 1..12):
  - `cicloDe(d: Date, inicioDia: number): { year: number; month: number }`
  - `cicloRange(year: number, month: number, inicioDia: number): { from: Date; to: Date }`
  - `cicloAtual(inicioDia: number, now?: Date)`, `cicloAnterior(year: number, month: number)` → `{ year, month }`
  - `cicloCompleto(from: Date, to: Date, inicioDia: number): { year: number; month: number } | null`
  - `cicloLabel(year: number, month: number): string` → `"Novembro de 2026"` (usa `MONTHS_PT`)
  - `cicloSub(year: number, month: number, inicioDia: number): string` → `"25/10 – 24/11/2026"`
- Produces (`hooks/usePreferencias.ts`): `usePreferencias()` (queryKey `["preferencias"]`), `useMesInicioDia(): number` (`data?.mes_inicio_dia ?? 1`), `useUpdatePreferencias()` (invalida `["preferencias"]`, `["graphs"]`, `orcamentosKey`, `gastosFixosKey`, `["transacoes"]` — confirme as keys nos hooks existentes).
- Produces (`types/api.ts`): `Preferencias { mes_inicio_dia: number }`; `ConfigsExport.mes_inicio_dia?: number`; `ConfigImportResult.preferencias: { mes_inicio_dia_aplicado: boolean }`.
- Changed signatures: `previousRange(range: PeriodRange, inicioDia: number)`, `refYearMonth(range: PeriodRange, inicioDia: number)`.

- [ ] **Step 1: Instalar vitest** (`cd frontend && npm i -D vitest`), adicionar script `test`.
- [ ] **Step 2: Failing tests** (`lib/ciclo.test.ts`) — mesmos casos da Task 1 em TS, mais:

```ts
expect(cicloLabel(2026, 11)).toBe("Novembro de 2026");
expect(cicloSub(2026, 11, 25)).toBe("25/10 – 24/11/2026");
// "Ano" com D=25 a partir de 31/12/2026: ano do ciclo atual = 2027
expect(cicloAtual(25, new Date(2026, 11, 31))).toEqual({ year: 2027, month: 1 });
```

E em `useGraph`/`previousRange` (pode ficar no mesmo arquivo de teste, importando de `@/hooks/useGraph` se o alias resolver no vitest; senão mova `previousRange` para `lib/ciclo.ts` e reexporte):

```ts
expect(previousRange({ date_from: "2026-10-25", date_to: "2026-11-24" }, 25))
  .toEqual({ date_from: "2026-09-25", date_to: "2026-10-24" });
expect(previousRange({ date_from: "2026-10-01", date_to: "2026-10-31" }, 1))
  .toEqual({ date_from: "2026-09-01", date_to: "2026-09-30" });
```

- [ ] **Step 3: Run — expect FAIL** (`npm test`)
- [ ] **Step 4: Implement `lib/ciclo.ts`, `previousRange`, `refYearMonth`** — `previousRange` usa `cicloCompleto` → `cicloAnterior` e mantém o fallback de mesma duração. Formate datas ISO com `date-fns/format` (não `toISOString`, que desloca fuso).
- [ ] **Step 5: Run — expect PASS**
- [ ] **Step 6: `usePeriod` por ciclo** — `resolveRange(id, now, inicioDia)` e `buildOptions(now, inicioDia)` com a semântica da spec (mês atual/anterior = ciclos; 3m/6m = de `cicloRange` de N−1 ciclos atrás até o fim do atual; "Ano de AAAA" com AAAA = `cicloAtual().year`, de `cicloRange(AAAA,1).from` a `cicloRange(AAAA,12).to`). Label do mês = `cicloLabel`, sub = `cicloSub`. `usePeriod` lê `useMesInicioDia()`.
- [ ] **Step 7: Callers** — `kpis.tsx` e `tabs/orcamento.tsx` passam `useMesInicioDia()` para `previousRange`/`refYearMonth`.
- [ ] **Step 8: Gate no shell** — `shell.tsx` não renderiza navbar (que contém o `PeriodSelector`) nem o `<Outlet />` enquanto `usePreferencias().isPending` (um loader simples no lugar); em erro, segue com D = 1 (o `useMesInicioDia` já faz o fallback). Transações (`features/transacoes/transacoes.tsx`) usa `usePeriod` e passa a filtrar por ciclo sem mudança própria.
- [ ] **Step 9: Verificar** — `npm run typecheck && npm run lint && npm test` sem erros.
- [ ] **Step 10: Commit** — `feat(front): período e KPIs por ciclo`

---

### Task 6: Telas — Configurações, Orçamentos, marcar pago, import/export

**Files:**
- Modify: `frontend/src/features/configuracoes/configuracoes.tsx`
- Modify: `frontend/src/features/orcamentos/orcamentos.tsx`, `frontend/src/features/orcamentos/marcar-pago-dialog.tsx`
- Modify: `frontend/src/features/import-export/import-export.tsx`
- Modify: `frontend/src/lib/ciclo.ts`, `frontend/src/lib/ciclo.test.ts`

**Interfaces:**
- Consumes: Task 5 (`cicloAtual`, `cicloRange`, `cicloLabel`, `cicloSub`, `useMesInicioDia`, `useUpdatePreferencias`, tipos).
- Produces (`lib/ciclo.ts`): `dataSugerida(year: number, month: number, dueDay: number, inicioDia: number): string` (ISO `YYYY-MM-DD`).

- [ ] **Step 1: Failing tests de `dataSugerida`**

```ts
expect(dataSugerida(2026, 11, 28, 25)).toBe("2026-10-28");
expect(dataSugerida(2026, 11, 10, 25)).toBe("2026-11-10");
expect(dataSugerida(2026, 3, 30, 25)).toBe("2026-02-28"); // 30 ≥ D → fev; 30/02 não existe
expect(dataSugerida(2026, 2, 31, 1)).toBe("2026-02-28");
```

- [ ] **Step 2: Run — FAIL; implement** (`dueDay ≥ inicioDia && inicioDia > 1` → mês anterior do ciclo; senão mês do ciclo; clamp ao último dia do mês); **run — PASS**.
- [ ] **Step 3: Marcar pago** — `marcar-pago-dialog.tsx` usa `dataSugerida(year, month, gastoFixo.due_day ?? hoje.getDate(), inicioDia)` no lugar da montagem manual (remove o `Math.min(day, 28)`). Sem `due_day`, usa o dia de hoje pela mesma função.
- [ ] **Step 4: Orçamentos** — estado inicial `year/month` = `cicloAtual(inicioDia)` (e `YEARS` derivado desse ano); cabeçalho mostra `{cicloLabel} · {cicloSub}` quando `inicioDia > 1`, e só `cicloLabel` com D = 1. Como o estado inicial depende de D, e o shell já garante D carregado (Task 5), `useState(() => cicloAtual(inicioDia))` basta.
- [ ] **Step 5: Card "Mês financeiro" em Configurações** — novo `section.board-card` (mesmo padrão do card Aparência, ícone `CalendarRange` do lucide): input numérico 1..28 com o valor atual, botão Salvar que chama `useUpdatePreferencias` e `toast.success`, prévia ao vivo `"{cicloLabel(atual)} = {cicloSub(atual)}"` calculada com o valor digitado, e o texto: *"O mês leva o nome do mês em que termina. Use 1 para o mês do calendário."* Valor fora de 1..28 desabilita o Salvar. Atualize o comentário do topo do arquivo (deixa de ser "apenas aparência").
- [ ] **Step 6: Import/export** — no resumo do import, acrescentar `· Mês financeiro: aplicado` / `não alterado` conforme `cfgResult.preferencias.mes_inicio_dia_aplicado`. O export já inclui o campo (vem do backend).
- [ ] **Step 7: Verificar** — `npm run typecheck && npm run lint && npm test`; subir o app (`docker compose up` ou Vite dev) e conferir manualmente: definir D = 25 → navbar mostra "Novembro de 2026" (sub `25/10 – 24/11/2026`), Orçamentos abre em Novembro, exportar JSON contém `"mes_inicio_dia": 25`, voltar para 1 restaura o comportamento antigo.
- [ ] **Step 8: Commit** — `feat(front): configuração do mês financeiro e telas por ciclo`
