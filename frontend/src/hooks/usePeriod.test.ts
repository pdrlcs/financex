import { describe, expect, it } from "vitest";

import { buildOptions, resolveRange } from "@/hooks/usePeriod";

const d = (y: number, m: number, day: number) => new Date(y, m - 1, day);

describe("resolveRange com D=25 (hoje 26/10/2026 → ciclo Novembro)", () => {
  const now = d(2026, 10, 26);
  it("mês atual e anterior são ciclos", () => {
    expect(resolveRange("mes-atual", now, 25)).toEqual({
      date_from: "2026-10-25",
      date_to: "2026-11-24",
    });
    expect(resolveRange("mes-anterior", now, 25)).toEqual({
      date_from: "2026-09-25",
      date_to: "2026-10-24",
    });
  });
  it("3m e 6m terminam no fim do ciclo atual", () => {
    expect(resolveRange("3m", now, 25)).toEqual({
      date_from: "2026-08-25",
      date_to: "2026-11-24",
    });
    expect(resolveRange("6m", now, 25)).toEqual({
      date_from: "2026-05-25",
      date_to: "2026-11-24",
    });
  });
  it("ano usa os ciclos Janeiro..Dezembro", () => {
    expect(resolveRange("ano", now, 25)).toEqual({
      date_from: "2025-12-25",
      date_to: "2026-12-24",
    });
  });
});

describe("virada de ano com D=25 (hoje 26/12/2026 → ciclo Janeiro/2027)", () => {
  const now = d(2026, 12, 26);
  it("ano atual já é 2027", () => {
    expect(resolveRange("ano", now, 25)).toEqual({
      date_from: "2026-12-25",
      date_to: "2027-12-24",
    });
    const labels = buildOptions(now, 25).map((o) => o.label);
    expect(labels).toContain("Janeiro de 2027");
    expect(labels).toContain("Ano de 2027");
  });
});

describe("D=1 continua sendo mês-calendário", () => {
  it("6m e ano", () => {
    const now = d(2026, 10, 26);
    expect(resolveRange("6m", now, 1)).toEqual({
      date_from: "2026-05-01",
      date_to: "2026-10-31",
    });
    expect(resolveRange("ano", now, 1)).toEqual({
      date_from: "2026-01-01",
      date_to: "2026-12-31",
    });
  });
});
