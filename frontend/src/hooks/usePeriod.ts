import { format, parseISO } from "date-fns";
import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";

import { useMesInicioDia } from "@/hooks/usePreferencias";
import {
  cicloAnterior,
  cicloAtual,
  cicloLabel,
  cicloRange,
  cicloSoma,
  isoDate,
  type YearMonth,
} from "@/lib/ciclo";

/**
 * Período global do Dashboard (PORT_FRONTEND.md §4.4). Vive nos search params
 * da URL (`?periodo=<id>`) — compartilhável e sobrevive a refresh. Resolve para
 * um range `{ date_from, date_to }` (ISO "YYYY-MM-DD") consumido pelos
 * endpoints `/graphs`. "Mês" é o ciclo (mês financeiro) definido pelo dia de
 * início das preferências (`lib/ciclo.ts`); com dia 1 é o mês-calendário.
 */

export type PeriodId = "mes-atual" | "mes-anterior" | "3m" | "6m" | "ano";

export interface PeriodOption {
  id: PeriodId;
  label: string;
  /** Subtítulo descritivo, calculado sobre a data atual. */
  sub: string;
}

export interface PeriodRange {
  date_from: string;
  date_to: string;
}

const DEFAULT_PERIOD: PeriodId = "mes-atual";

/** Range do ciclo `de` até o fim do ciclo `ate`. */
function spanRange(de: YearMonth, ate: YearMonth, inicioDia: number): PeriodRange {
  return {
    date_from: isoDate(cicloRange(de.year, de.month, inicioDia).from),
    date_to: isoDate(cicloRange(ate.year, ate.month, inicioDia).to),
  };
}

/** Calcula o range de cada preset relativo à data informada. */
export function resolveRange(id: PeriodId, now: Date, inicioDia: number): PeriodRange {
  const atual = cicloAtual(inicioDia, now);
  switch (id) {
    case "mes-anterior": {
      const ant = cicloAnterior(atual.year, atual.month);
      return spanRange(ant, ant, inicioDia);
    }
    case "3m":
      return spanRange(cicloSoma(atual.year, atual.month, -2), atual, inicioDia);
    case "6m":
      return spanRange(cicloSoma(atual.year, atual.month, -5), atual, inicioDia);
    case "ano":
      return spanRange(
        { year: atual.year, month: 1 },
        { year: atual.year, month: 12 },
        inicioDia,
      );
    case "mes-atual":
    default:
      return spanRange(atual, atual, inicioDia);
  }
}

export function buildOptions(now: Date, inicioDia: number): PeriodOption[] {
  const atual = cicloAtual(inicioDia, now);
  const ant = cicloAnterior(atual.year, atual.month);
  const range = (id: PeriodId) => {
    const r = resolveRange(id, now, inicioDia);
    return `${format(parseISO(r.date_from), "dd/MM")} – ${format(parseISO(r.date_to), "dd/MM/yyyy")}`;
  };

  return [
    {
      id: "mes-atual",
      label: cicloLabel(atual.year, atual.month),
      sub: range("mes-atual"),
    },
    {
      id: "mes-anterior",
      label: cicloLabel(ant.year, ant.month),
      sub: range("mes-anterior"),
    },
    { id: "3m", label: "Últimos 3 meses", sub: range("3m") },
    { id: "6m", label: "Últimos 6 meses", sub: range("6m") },
    { id: "ano", label: `Ano de ${atual.year}`, sub: range("ano") },
  ];
}

function parsePeriod(value: string | null): PeriodId {
  const valid: PeriodId[] = ["mes-atual", "mes-anterior", "3m", "6m", "ano"];
  return valid.includes(value as PeriodId) ? (value as PeriodId) : DEFAULT_PERIOD;
}

export function usePeriod() {
  const [searchParams, setSearchParams] = useSearchParams();
  const periodo = parsePeriod(searchParams.get("periodo"));

  // Data de referência fixada por render — evita recomputar ranges a cada chamada.
  const now = useMemo(() => new Date(), []);
  const inicioDia = useMesInicioDia();
  const options = useMemo(() => buildOptions(now, inicioDia), [now, inicioDia]);
  const range = useMemo(
    () => resolveRange(periodo, now, inicioDia),
    [periodo, now, inicioDia],
  );

  const setPeriodo = useCallback(
    (next: PeriodId) => {
      setSearchParams(
        (prev) => {
          const params = new URLSearchParams(prev);
          if (next === DEFAULT_PERIOD) {
            params.delete("periodo");
          } else {
            params.set("periodo", next);
          }
          return params;
        },
        { replace: true },
      );
    },
    [setSearchParams],
  );

  return { periodo, setPeriodo, range, options };
}
