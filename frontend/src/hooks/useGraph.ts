import { useQuery } from "@tanstack/react-query";
import { differenceInCalendarDays, subDays } from "date-fns";

import { api } from "@/lib/api";
import {
  cicloAnterior,
  cicloCompleto,
  cicloRange,
  isoDate,
  parseIsoDate,
} from "@/lib/ciclo";
import type { PeriodRange } from "@/hooks/usePeriod";

/**
 * Hook genérico para os endpoints de `/graphs` (PORT_FRONTEND.md §4.3). Todas as
 * mutations de CRUD invalidam `["graphs"]`, então qualquer gráfico se atualiza
 * quando os dados mudam. O período global e o `exclude_tags` por card entram como
 * params e fazem parte da queryKey (refetch automático ao mudar).
 */

export interface GraphParams {
  date_from?: string;
  date_to?: string;
  type?: string;
  granularity?: string;
  /** CSV de IDs de tag (ex: "1,4,9"). */
  exclude_tags?: string;
  /** Filtra por uma única tag (heatmap). */
  tag_id?: number;
  agregacao?: string;
  limit?: number;
  window?: number;
  year?: number;
  month?: number;
}

export function useGraph<T>(endpoint: string, params: GraphParams = {}) {
  return useQuery({
    queryKey: ["graphs", endpoint, params],
    queryFn: ({ signal }) =>
      api.get<T>(`/graphs/${endpoint}`, params as Record<string, string | number>, signal),
  });
}

/** Junta range global + exclude_tags (IDs) nos params comuns de `/graphs`. */
export function graphParams(range: PeriodRange, excludeTags: number[] = []): GraphParams {
  return {
    date_from: range.date_from,
    date_to: range.date_to,
    exclude_tags: excludeTags.length ? excludeTags.join(",") : undefined,
  };
}

/**
 * Range imediatamente anterior (para deltas dos KPIs). Espelha a lógica do
 * backend (`variacao_tags`): se o range é um ciclo (mês financeiro) cheio, usa o
 * ciclo anterior; senão, a janela de mesma duração logo antes de date_from.
 */
export function previousRange(range: PeriodRange, inicioDia: number): PeriodRange {
  const from = parseIsoDate(range.date_from);
  const to = parseIsoDate(range.date_to);

  const ciclo = cicloCompleto(from, to, inicioDia);
  if (ciclo) {
    const prev = cicloAnterior(ciclo.year, ciclo.month);
    const r = cicloRange(prev.year, prev.month, inicioDia);
    return { date_from: isoDate(r.from), date_to: isoDate(r.to) };
  }

  const durationDays = differenceInCalendarDays(to, from) + 1;
  const prevTo = subDays(from, 1);
  const prevFrom = subDays(prevTo, durationDays - 1);
  return { date_from: isoDate(prevFrom), date_to: isoDate(prevTo) };
}
