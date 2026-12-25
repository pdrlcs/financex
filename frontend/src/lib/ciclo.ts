import { addMonths, format, isSameDay, startOfMonth, subDays } from "date-fns";

import { MONTHS_PT } from "@/lib/constants";

/**
 * Mês financeiro (ciclo). Com dia de início D, o ciclo "M/AAAA" vai do dia D
 * do mês anterior até o dia D-1 de M — leva o nome do mês em que termina. Com
 * D = 1 é o mês-calendário. Espelha `backend/app/services/ciclo.py`; toda a
 * aritmética de ciclo do frontend passa por aqui. `month` é sempre 1..12.
 */

export interface YearMonth {
  year: number;
  month: number;
}

export interface CicloRange {
  from: Date;
  to: Date;
}

const ym = (d: Date): YearMonth => ({ year: d.getFullYear(), month: d.getMonth() + 1 });

export function cicloDe(d: Date, inicioDia: number): YearMonth {
  const shifted = subDays(d, inicioDia - 1);
  return ym(inicioDia > 1 ? addMonths(startOfMonth(shifted), 1) : shifted);
}

export function cicloRange(year: number, month: number, inicioDia: number): CicloRange {
  const first = new Date(year, month - 1, 1);
  if (inicioDia === 1) return { from: first, to: new Date(year, month, 0) };
  const prev = addMonths(first, -1);
  return {
    from: new Date(prev.getFullYear(), prev.getMonth(), inicioDia),
    to: new Date(year, month - 1, inicioDia - 1),
  };
}

export function cicloAtual(inicioDia: number, now: Date = new Date()): YearMonth {
  return cicloDe(now, inicioDia);
}

export function cicloAnterior(year: number, month: number): YearMonth {
  return ym(addMonths(new Date(year, month - 1, 1), -1));
}

/** Soma `n` ciclos (pode ser negativo) a um year/month. */
export function cicloSoma(year: number, month: number, n: number): YearMonth {
  return ym(addMonths(new Date(year, month - 1, 1), n));
}

/** year/month se o range é exatamente um ciclo; senão null. */
export function cicloCompleto(from: Date, to: Date, inicioDia: number): YearMonth | null {
  const c = cicloDe(from, inicioDia);
  const r = cicloRange(c.year, c.month, inicioDia);
  return isSameDay(r.from, from) && isSameDay(r.to, to) ? c : null;
}

/** "Novembro de 2026". */
export function cicloLabel(year: number, month: number): string {
  return `${MONTHS_PT[month - 1]} de ${year}`;
}

/** "25/10 – 24/11/2026". */
export function cicloSub(year: number, month: number, inicioDia: number): string {
  const { from, to } = cicloRange(year, month, inicioDia);
  return `${format(from, "dd/MM")} – ${format(to, "dd/MM/yyyy")}`;
}

/** ISO "YYYY-MM-DD" em horário local (toISOString desloca pelo fuso). */
export const isoDate = (d: Date) => format(d, "yyyy-MM-dd");

/** Parse de "YYYY-MM-DD" como data local. */
export const parseIsoDate = (s: string) => new Date(`${s}T00:00:00`);
