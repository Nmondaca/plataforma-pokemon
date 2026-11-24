import { Suspense } from "react";

import { Pagination } from "@/components/pagination";
import { PokemonCard } from "@/components/pokemon-card";
import { SearchFilters } from "@/components/search-filters";
import { FiltersSkeleton, GridSkeleton } from "@/components/skeletons";
import { PAGE_SIZE, type PokemonSort, getPokemonPage, getTypes } from "@/lib/data";

const SORTS: PokemonSort[] = ["dex", "name", "base_total"];

/**
 * Listado. El título y los placeholders son estáticos (static shell); los filtros y
 * resultados dependen de la URL (searchParams), así que van dentro de <Suspense>.
 */
export default function HomePage({ searchParams }: PageProps<"/">) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Pokédex</h1>
        <p className="mt-1 text-zinc-500">
          Busca por nombre en español o inglés, filtra por tipo y generación.
        </p>
      </div>
      <Suspense fallback={<FiltersSkeleton />}>
        <Filters />
      </Suspense>
      <Suspense fallback={<GridSkeleton />}>
        <Results searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

async function Filters() {
  const types = await getTypes();
  return <SearchFilters types={types} />;
}

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

async function Results({ searchParams }: Pick<PageProps<"/">, "searchParams">) {
  const sp = await searchParams;
  const q = first(sp.q)?.slice(0, 50);
  const type = first(sp.type);
  const gen = Number(first(sp.gen));
  const generation = Number.isInteger(gen) && gen >= 1 && gen <= 9 ? gen : undefined;
  const sortParam = first(sp.sort) as PokemonSort | undefined;
  const sort = sortParam && SORTS.includes(sortParam) ? sortParam : "dex";
  const includeForms = first(sp.forms) === "1";
  const page = Math.max(1, Number.parseInt(first(sp.page) ?? "1", 10) || 1);

  const data = await getPokemonPage({ q, type, generation, includeForms, sort, page });
  if (data === null) {
    return <p className="text-zinc-500">El filtro indicado no existe.</p>;
  }
  if (data.items.length === 0) {
    return (
      <p className="py-12 text-center text-zinc-500">
        No se encontraron Pokémon{q ? ` para «${q}»` : ""}.
      </p>
    );
  }

  // Parámetros actuales (sin page) para que la paginación conserve los filtros.
  const keep = Object.fromEntries(
    Object.entries({ q, type, gen: generation?.toString(), sort: sort === "dex" ? undefined : sort, forms: includeForms ? "1" : undefined })
      .filter((e): e is [string, string] => Boolean(e[1])),
  );

  return (
    <div className="flex flex-col gap-6">
      <p className="text-sm text-zinc-500">
        {data.total} resultado{data.total === 1 ? "" : "s"}
      </p>
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
        {data.items.map((p) => (
          <PokemonCard key={p.id} pokemon={p} />
        ))}
      </div>
      <Pagination page={page} totalPages={Math.ceil(data.total / PAGE_SIZE)} params={keep} />
    </div>
  );
}
