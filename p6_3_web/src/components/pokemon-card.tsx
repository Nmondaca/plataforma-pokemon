import Link from "next/link";

import type { PokemonListItem } from "@/lib/api/types";
import { dexNumber, titleCase } from "@/lib/format";

import { PokemonImage } from "./pokemon-image";
import { TypeBadge } from "./type-badge";

export function PokemonCard({ pokemon }: { pokemon: PokemonListItem }) {
  return (
    <Link
      href={`/pokemon/${pokemon.id}`}
      prefetch={true}
      className="group flex flex-col items-center gap-2 rounded-2xl border border-zinc-200 bg-white p-3 shadow-sm transition hover:-translate-y-0.5 hover:border-zinc-300 hover:shadow-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-500 dark:border-zinc-800 dark:bg-zinc-900 dark:hover:border-zinc-700"
    >
      <span className="self-start font-mono text-xs text-zinc-400">
        {dexNumber(pokemon.species_id)}
      </span>
      <div className="flex h-28 w-28 items-center justify-center">
        <PokemonImage src={pokemon.sprites.official_artwork} alt={pokemon.name} size={112} />
      </div>
      <div className="text-center">
        <p className="font-semibold group-hover:text-red-600 dark:group-hover:text-red-400">
          {pokemon.name}
        </p>
        {!pokemon.is_default && (
          <p className="text-xs text-zinc-500">{titleCase(pokemon.identifier)}</p>
        )}
      </div>
      <div className="flex flex-wrap justify-center gap-1">
        {pokemon.types.map((t) => (
          <TypeBadge key={t.id} type={t} size="sm" />
        ))}
      </div>
    </Link>
  );
}
