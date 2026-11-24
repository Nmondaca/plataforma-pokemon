"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

import type { Ref } from "@/lib/api/types";

const GENERATIONS = [1, 2, 3, 4, 5, 6, 7, 8, 9];
const DEBOUNCE_MS = 300;

/**
 * Búsqueda y filtros. El estado vive en la URL (?q=&type=&gen=...), así una búsqueda se
 * puede compartir o recargar, y el servidor renderiza los resultados.
 */
export function SearchFilters({ types }: { types: Ref[] }) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const [isPending, startTransition] = useTransition();
  const [query, setQuery] = useState(searchParams.get("q") ?? "");

  function update(changes: Record<string, string | null>) {
    const params = new URLSearchParams(searchParams.toString());
    for (const [key, value] of Object.entries(changes)) {
      if (value) params.set(key, value);
      else params.delete(key);
    }
    params.delete("page"); // cualquier cambio de filtro vuelve a la página 1
    const qs = params.toString();
    startTransition(() => router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false }));
  }

  // Debounce: espera a que el usuario deje de escribir antes de navegar.
  useEffect(() => {
    if (query === (searchParams.get("q") ?? "")) return;
    const timer = setTimeout(() => update({ q: query.trim() || null }), DEBOUNCE_MS);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query]);

  const selectClass =
    "rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm dark:border-zinc-700 dark:bg-zinc-900";

  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center">
      <div className="relative flex-1 sm:min-w-64">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Buscar por nombre (tolera errores: «pikachuu»)"
          aria-label="Buscar Pokémon"
          className="w-full rounded-lg border border-zinc-300 bg-white px-4 py-2 text-sm shadow-sm outline-none focus:border-red-500 focus:ring-2 focus:ring-red-500/20 dark:border-zinc-700 dark:bg-zinc-900"
        />
        {isPending && (
          <span className="absolute top-1/2 right-3 -translate-y-1/2 text-xs text-zinc-400">
            buscando…
          </span>
        )}
      </div>
      <select
        aria-label="Filtrar por tipo"
        value={searchParams.get("type") ?? ""}
        onChange={(e) => update({ type: e.target.value || null })}
        className={selectClass}
      >
        <option value="">Todos los tipos</option>
        {types.map((t) => (
          <option key={t.id} value={t.identifier}>
            {t.name}
          </option>
        ))}
      </select>
      <select
        aria-label="Filtrar por generación"
        value={searchParams.get("gen") ?? ""}
        onChange={(e) => update({ gen: e.target.value || null })}
        className={selectClass}
      >
        <option value="">Todas las generaciones</option>
        {GENERATIONS.map((g) => (
          <option key={g} value={g}>
            Generación {g}
          </option>
        ))}
      </select>
      <select
        aria-label="Ordenar"
        value={searchParams.get("sort") ?? "dex"}
        onChange={(e) => update({ sort: e.target.value === "dex" ? null : e.target.value })}
        className={selectClass}
      >
        <option value="dex">N.º Pokédex</option>
        <option value="name">Nombre</option>
        <option value="base_total">Total de stats</option>
      </select>
      <label className="flex items-center gap-2 text-sm text-zinc-600 dark:text-zinc-400">
        <input
          type="checkbox"
          checked={searchParams.get("forms") === "1"}
          onChange={(e) => update({ forms: e.target.checked ? "1" : null })}
          className="h-4 w-4 accent-red-600"
        />
        Incluir formas (megas, gigamax…)
      </label>
    </div>
  );
}
