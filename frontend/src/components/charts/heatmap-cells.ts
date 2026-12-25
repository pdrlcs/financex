/** Grade de dias do mapa de calor (E1), separada do componente para teste. */

/** Offset Monday-first: 0 = segunda … 6 = domingo. */
function mondayOffset(d: Date): number {
  return (d.getDay() + 6) % 7;
}

export type Cell = { key: string; day: number; value: number; inRange: boolean } | null;

/**
 * Células de um mês: vazios de alinhamento + um quadrado por dia. Dias fora do
 * range [dateFrom, dateTo] (ISO) — ex.: o começo de outubro num ciclo que vai
 * de 25/10 a 24/11 — ficam marcados `inRange: false` e sem valor.
 */
export function monthCells(
  year: number,
  month: number,
  valueByDate: Map<string, number>,
  dateFrom: string,
  dateTo: string,
): Cell[] {
  const first = new Date(year, month, 1);
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const cells: Cell[] = [];
  for (let i = 0; i < mondayOffset(first); i++) cells.push(null);
  for (let day = 1; day <= daysInMonth; day++) {
    const iso = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    const inRange = iso >= dateFrom && iso <= dateTo;
    cells.push({ key: iso, day, value: inRange ? (valueByDate.get(iso) ?? 0) : 0, inRange });
  }
  return cells;
}
