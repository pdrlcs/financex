import { describe, expect, it } from "vitest";

import { previousRange } from "@/hooks/useGraph";
import {
  cicloAnterior,
  cicloAtual,
  cicloCompleto,
  cicloDe,
  cicloLabel,
  cicloRange,
  cicloSub,
  dataSugerida,
} from "@/lib/ciclo";

// Datas locais (mês 0-based no construtor do Date).
const d = (y: number, m: number, day: number) => new Date(y, m - 1, day);

describe("cicloDe", () => {
  it("nomeia o ciclo pelo mês em que termina", () => {
    expect(cicloDe(d(2026, 10, 25), 25)).toEqual({ year: 2026, month: 11 });
    expect(cicloDe(d(2026, 10, 24), 25)).toEqual({ year: 2026, month: 10 });
    expect(cicloDe(d(2026, 11, 24), 25)).toEqual({ year: 2026, month: 11 });
    expect(cicloDe(d(2025, 12, 25), 25)).toEqual({ year: 2026, month: 1 });
  });
  it("com D=1 é o mês-calendário", () => {
    expect(cicloDe(d(2026, 11, 1), 1)).toEqual({ year: 2026, month: 11 });
    expect(cicloDe(d(2026, 11, 30), 1)).toEqual({ year: 2026, month: 11 });
  });
});

describe("cicloRange", () => {
  it("vai do dia D do mês anterior ao dia D-1", () => {
    expect(cicloRange(2026, 11, 25)).toEqual({
      from: d(2026, 10, 25),
      to: d(2026, 11, 24),
    });
    expect(cicloRange(2026, 1, 25)).toEqual({
      from: d(2025, 12, 25),
      to: d(2026, 1, 24),
    });
    expect(cicloRange(2026, 3, 28)).toEqual({ from: d(2026, 2, 28), to: d(2026, 3, 27) });
  });
  it("com D=1 é o mês inteiro", () => {
    expect(cicloRange(2026, 2, 1)).toEqual({ from: d(2026, 2, 1), to: d(2026, 2, 28) });
  });
});

describe("cicloAtual / cicloAnterior / cicloCompleto", () => {
  it("usa o ciclo de hoje, inclusive na virada do ano", () => {
    expect(cicloAtual(25, d(2026, 10, 26))).toEqual({ year: 2026, month: 11 });
    expect(cicloAtual(25, d(2026, 12, 31))).toEqual({ year: 2027, month: 1 });
    expect(cicloAnterior(2026, 1)).toEqual({ year: 2025, month: 12 });
  });
  it("reconhece um range que é exatamente um ciclo", () => {
    expect(cicloCompleto(d(2026, 10, 25), d(2026, 11, 24), 25)).toEqual({
      year: 2026,
      month: 11,
    });
    expect(cicloCompleto(d(2026, 10, 1), d(2026, 10, 31), 25)).toBeNull();
    expect(cicloCompleto(d(2026, 10, 1), d(2026, 10, 31), 1)).toEqual({
      year: 2026,
      month: 10,
    });
  });
});

describe("rótulos", () => {
  it("formata nome e intervalo do ciclo", () => {
    expect(cicloLabel(2026, 11)).toBe("Novembro de 2026");
    expect(cicloSub(2026, 11, 25)).toBe("25/10 – 24/11/2026");
  });
});

describe("previousRange", () => {
  it("ciclo completo compara com o ciclo anterior", () => {
    expect(previousRange({ date_from: "2026-10-25", date_to: "2026-11-24" }, 25)).toEqual(
      {
        date_from: "2026-09-25",
        date_to: "2026-10-24",
      },
    );
  });
  it("mês-calendário com D=1 compara com o mês anterior", () => {
    expect(previousRange({ date_from: "2026-10-01", date_to: "2026-10-31" }, 1)).toEqual({
      date_from: "2026-09-01",
      date_to: "2026-09-30",
    });
  });
  it("range arbitrário usa janela de mesma duração", () => {
    expect(previousRange({ date_from: "2026-10-11", date_to: "2026-10-20" }, 25)).toEqual(
      {
        date_from: "2026-10-01",
        date_to: "2026-10-10",
      },
    );
  });
});

describe("dataSugerida", () => {
  it("vencimento ≥ D cai no mês anterior do ciclo", () => {
    expect(dataSugerida(2026, 11, 28, 25)).toBe("2026-10-28");
  });
  it("vencimento < D cai no mês que dá nome ao ciclo", () => {
    expect(dataSugerida(2026, 11, 10, 25)).toBe("2026-11-10");
  });
  it("dia inexistente vai para o último dia do mês", () => {
    expect(dataSugerida(2026, 3, 30, 25)).toBe("2026-02-28");
    expect(dataSugerida(2026, 2, 31, 1)).toBe("2026-02-28");
  });
});
