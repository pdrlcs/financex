import { useState } from "react";
import { Outlet } from "react-router-dom";

import { usePreferencias } from "@/hooks/usePreferencias";

import { Navbar } from "./navbar";
import { Sidebar } from "./sidebar";

/**
 * Shell principal: navbar fixa no topo, sidebar à esquerda (drawer no mobile),
 * conteúdo do contexto ativo via <Outlet /> (React Router). Só renderiza depois
 * de carregar as preferências: o dia de início do mês financeiro define todos os
 * períodos, e sem ele os gráficos abririam no mês-calendário e depois "pulariam".
 * Em erro segue com o fallback (dia 1).
 */
export function Shell() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const preferencias = usePreferencias();

  if (preferencias.isPending) {
    return (
      <div className="grid h-full place-items-center bg-background">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-muted border-t-primary" />
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      <Navbar onOpenMenu={() => setSidebarOpen(true)} />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
        <main className="flex-1 overflow-y-auto bg-background p-5">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
