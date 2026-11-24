import type { Metadata } from "next";

import { TypeBadge } from "@/components/type-badge";
import { TypeCalculator } from "@/components/type-calculator";
import { getEfficacy } from "@/lib/data";

export const metadata: Metadata = {
  title: "Tabla de tipos",
  description: "Efectividad de cada tipo atacante contra cada tipo defensor.",
};

const CELL: Record<number, { label: string; className: string }> = {
  0: { label: "0", className: "bg-zinc-800 text-white dark:bg-black" },
  50: { label: "½", className: "bg-red-200 text-red-900 dark:bg-red-950 dark:text-red-200" },
  100: { label: "", className: "" },
  200: { label: "2", className: "bg-emerald-300 text-emerald-950 dark:bg-emerald-800 dark:text-emerald-50" },
};

/** Página totalmente estática: la matriz se obtiene con 'use cache' y entra en el build. */
export default async function TypesPage() {
  const efficacy = await getEfficacy();

  return (
    <div className="flex flex-col gap-10">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Tabla de tipos</h1>
        <p className="mt-1 text-zinc-500">
          Filas: tipo del ataque. Columnas: tipo del Pokémon que lo recibe.
        </p>
      </div>

      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold">Calculadora defensiva</h2>
        <TypeCalculator efficacy={efficacy} />
      </section>

      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold">Matriz completa</h2>
        <div className="overflow-x-auto rounded-xl border border-zinc-200 dark:border-zinc-800">
          <table className="border-collapse text-xs">
            <thead>
              <tr>
                <th className="sticky left-0 bg-zinc-50 p-2 dark:bg-zinc-950">
                  <span className="sr-only">Atacante / defensor</span>
                </th>
                {efficacy.types.map((d) => (
                  <th key={d.id} className="p-1 align-bottom">
                    <span className="inline-block [writing-mode:vertical-rl] rotate-180">
                      <TypeBadge type={d} size="sm" />
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {efficacy.types.map((a) => (
                <tr key={a.id}>
                  <th className="sticky left-0 bg-zinc-50 p-1 text-right dark:bg-zinc-950">
                    <TypeBadge type={a} size="sm" />
                  </th>
                  {efficacy.types.map((d) => {
                    const factor = efficacy.factor[a.identifier][d.identifier];
                    const cell = CELL[factor];
                    return (
                      <td
                        key={d.id}
                        title={`${a.name} → ${d.name}: ×${factor / 100}`}
                        className={`h-8 w-8 border border-zinc-100 text-center font-bold dark:border-zinc-900 ${cell.className}`}
                      >
                        {cell.label}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
