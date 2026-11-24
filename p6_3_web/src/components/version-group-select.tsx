"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";

import { titleCase } from "@/lib/format";

/** Cambia de juego navegando a /pokemon/[key]/moves/[vg] (una URL estática por juego). */
export function VersionGroupSelect({
  pokemonId,
  current,
  options,
}: {
  pokemonId: number;
  current: string;
  options: string[];
}) {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();

  return (
    <label className="flex items-center gap-3 text-sm">
      <span className="text-zinc-500">Juego:</span>
      <select
        value={current}
        onChange={(e) =>
          startTransition(() =>
            router.push(`/pokemon/${pokemonId}/moves/${e.target.value}`, { scroll: false }),
          )
        }
        className="rounded-lg border border-zinc-300 bg-white px-3 py-2 dark:border-zinc-700 dark:bg-zinc-900"
      >
        {options.map((vg) => (
          <option key={vg} value={vg}>
            {titleCase(vg)}
          </option>
        ))}
      </select>
      {isPending && <span className="text-xs text-zinc-400">cargando…</span>}
    </label>
  );
}
