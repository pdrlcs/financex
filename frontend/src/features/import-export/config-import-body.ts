import type { ConfigsExport } from "@/types/api";

/** Corpo de POST /configs/import (o JSON exportado, com validação no backend). */
export type ConfigImportBody = Omit<ConfigsExport, "mes_inicio_dia"> & {
  mes_inicio_dia?: unknown;
};

const list = <T>(v: unknown): T[] => (Array.isArray(v) ? (v as T[]) : []);

/**
 * Monta o corpo do import a partir do JSON lido do arquivo. Listas ausentes
 * viram []; `mes_inicio_dia` vai como veio (o backend aceita "25" e rejeita
 * valores inválidos com erro visível) e só é omitido quando não existe — JSONs
 * antigos mantêm o valor atual.
 */
export function buildConfigImportBody(parsed: Record<string, unknown>): ConfigImportBody {
  return {
    tags: list(parsed.tags),
    contas: list(parsed.contas),
    orcamentos: list(parsed.orcamentos),
    gastos_fixos: list(parsed.gastos_fixos),
    ...(parsed.mes_inicio_dia !== undefined && { mes_inicio_dia: parsed.mes_inicio_dia }),
  };
}
