import { describe, expect, it } from "vitest";

import { buildConfigImportBody } from "./config-import-body";

describe("buildConfigImportBody", () => {
  it("repassa mes_inicio_dia como veio, para o backend validar", () => {
    expect(buildConfigImportBody({ mes_inicio_dia: "25" }).mes_inicio_dia).toBe("25");
    expect(buildConfigImportBody({ mes_inicio_dia: 25 }).mes_inicio_dia).toBe(25);
  });
  it("omite mes_inicio_dia quando ausente (mantém o valor atual)", () => {
    expect("mes_inicio_dia" in buildConfigImportBody({ tags: [] })).toBe(false);
  });
  it("normaliza listas ausentes ou inválidas para []", () => {
    expect(buildConfigImportBody({ tags: "x" })).toEqual({
      tags: [],
      contas: [],
      orcamentos: [],
      gastos_fixos: [],
    });
  });
});
