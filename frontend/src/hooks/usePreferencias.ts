import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { gastosFixosKey } from "@/hooks/useGastosFixos";
import { orcamentosKey } from "@/hooks/useOrcamentos";
import { transacoesKey } from "@/hooks/useTransacoes";
import { api } from "@/lib/api";
import type { Preferencias } from "@/types/api";

/**
 * Preferências globais (hoje: dia de início do mês financeiro). Mudar o dia
 * muda o que "mês" significa no app inteiro, então a mutation invalida tudo que
 * depende de mês (gráficos, orçamentos, gastos fixos, transações do período).
 */

export const preferenciasKey = ["preferencias"] as const;

export function usePreferencias() {
  return useQuery({
    queryKey: preferenciasKey,
    queryFn: ({ signal }) =>
      api.get<Preferencias>("/configs/preferencias", undefined, signal),
    staleTime: Infinity,
    // O shell espera esta query: com o backend fora, tenta só mais uma vez e
    // segue com o fallback (dia 1) em vez de ficar segundos no spinner.
    retry: 1,
    retryDelay: 500,
  });
}

/** Dia de início do mês financeiro (1..28); 1 = mês-calendário (fallback). */
export function useMesInicioDia(): number {
  return usePreferencias().data?.mes_inicio_dia ?? 1;
}

export function useUpdatePreferencias() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Preferencias) =>
      api.put<Preferencias>("/configs/preferencias", payload),
    onSuccess: (data) => {
      qc.setQueryData(preferenciasKey, data);
      qc.invalidateQueries({ queryKey: ["graphs"] });
      qc.invalidateQueries({ queryKey: orcamentosKey });
      qc.invalidateQueries({ queryKey: gastosFixosKey });
      qc.invalidateQueries({ queryKey: transacoesKey });
    },
  });
}
