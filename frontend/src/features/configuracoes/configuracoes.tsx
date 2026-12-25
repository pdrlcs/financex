import { CalendarRange, Moon, Palette, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { useTheme } from "@/components/layout/theme-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useMesInicioDia, useUpdatePreferencias } from "@/hooks/usePreferencias";
import { ApiError } from "@/lib/api";
import { cicloAtual, cicloLabel, cicloSub } from "@/lib/ciclo";
import { cn } from "@/lib/utils";

/**
 * Configurações (F6) — mínima por decisão do projeto (single-user, sem auth):
 * aparência/tema (local) e mês financeiro (preferência no backend).
 */
const THEME_OPTIONS = [
  { id: "light" as const, label: "Claro", icon: Sun },
  { id: "dark" as const, label: "Escuro", icon: Moon },
];

export function Configuracoes() {
  const { theme, setTheme } = useTheme();

  return (
    <div className="mx-auto max-w-2xl animate-rise space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Configurações</h1>
        <p className="mt-0.5 text-sm text-muted-foreground">
          Preferências do aplicativo.
        </p>
      </div>

      <section className="board-card space-y-4">
        <div className="flex items-center gap-2.5">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-muted text-muted-foreground">
            <Palette size={18} />
          </span>
          <div>
            <h2 className="font-semibold">Aparência</h2>
            <p className="text-[13px] text-muted-foreground">
              Escolha o tema da interface.
            </p>
          </div>
        </div>

        <div className="grid max-w-xs grid-cols-2 gap-2 rounded-md bg-muted p-1">
          {THEME_OPTIONS.map((opt) => {
            const on = theme === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setTheme(opt.id)}
                className={cn(
                  "inline-flex items-center justify-center gap-2 rounded-sm px-3 py-2 text-sm font-semibold transition-colors",
                  on
                    ? "bg-card text-primary shadow-fx-sm"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                <opt.icon size={16} />
                {opt.label}
              </button>
            );
          })}
        </div>
      </section>

      <MesFinanceiroCard />

      <section className="board-card">
        <h2 className="font-semibold">Sobre</h2>
        <p className="mt-1 text-[13px] text-muted-foreground">
          Financex — gestor financeiro pessoal. Aplicativo single-user; sem
          autenticação por decisão do projeto.
        </p>
      </section>
    </div>
  );
}

/** Dia de início do mês financeiro (1..28), com prévia do ciclo atual. */
function MesFinanceiroCard() {
  const atualDia = useMesInicioDia();
  const update = useUpdatePreferencias();
  const [valor, setValor] = useState(String(atualDia));

  useEffect(() => setValor(String(atualDia)), [atualDia]);

  const dia = Number(valor);
  const valido = Number.isInteger(dia) && dia >= 1 && dia <= 28;
  const ciclo = valido ? cicloAtual(dia) : null;

  const salvar = async () => {
    if (!valido) return;
    try {
      await update.mutateAsync({ mes_inicio_dia: dia });
      toast.success("Mês financeiro atualizado.");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Falha ao salvar.");
    }
  };

  return (
    <section className="board-card space-y-4">
      <div className="flex items-center gap-2.5">
        <span className="grid h-9 w-9 place-items-center rounded-lg bg-muted text-muted-foreground">
          <CalendarRange size={18} />
        </span>
        <div>
          <h2 className="font-semibold">Mês financeiro</h2>
          <p className="text-[13px] text-muted-foreground">
            Dia em que o seu mês começa (ex.: vencimento do cartão). O mês leva o nome do
            mês em que termina. Use 1 para o mês do calendário.
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Input
          type="number"
          min={1}
          max={28}
          value={valor}
          onChange={(e) => setValor(e.target.value)}
          className="w-24"
          aria-label="Dia de início do mês financeiro"
        />
        <Button
          onClick={salvar}
          disabled={!valido || dia === atualDia || update.isPending}
        >
          {update.isPending ? "Salvando…" : "Salvar"}
        </Button>
        <p className="text-[13px] text-muted-foreground">
          {ciclo ? (
            <>
              <span className="font-medium text-foreground">
                {cicloLabel(ciclo.year, ciclo.month)}
              </span>{" "}
              = {cicloSub(ciclo.year, ciclo.month, dia)}
            </>
          ) : (
            "Escolha um dia entre 1 e 28."
          )}
        </p>
      </div>
    </section>
  );
}
