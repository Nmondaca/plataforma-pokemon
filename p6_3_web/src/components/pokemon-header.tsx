import Link from "next/link";

import type { PokemonDetail } from "@/lib/api/types";
import { TYPE_COLORS, dexNumber, formLabel } from "@/lib/format";

import { PokemonImage } from "./pokemon-image";
import { TypeBadge } from "./type-badge";

export function PokemonHeader({ pokemon, compact = false }: { pokemon: PokemonDetail; compact?: boolean }) {
  const main = TYPE_COLORS[pokemon.types[0]?.identifier]?.bg ?? "#888";
  const base = pokemon.varieties.find((v) => v.is_default)?.identifier ?? pokemon.identifier;

  return (
    <header
      className="relative overflow-hidden rounded-3xl border border-zinc-200 p-6 dark:border-zinc-800"
      style={{ background: `linear-gradient(135deg, ${main}33 0%, transparent 70%)` }}
    >
      <div className={`flex flex-col items-center gap-6 ${compact ? "sm:flex-row" : "md:flex-row"}`}>
        <div className={compact ? "h-28 w-28" : "h-56 w-56"}>
          <PokemonImage
            src={pokemon.sprites.official_artwork}
            alt={pokemon.name}
            size={compact ? 112 : 224}
            eager
          />
        </div>
        <div className="flex flex-col items-center gap-2 md:items-start">
          <span className="font-mono text-sm text-zinc-500">{dexNumber(pokemon.species_id)}</span>
          <h1 className="text-4xl font-bold tracking-tight">
            {compact ? (
              <Link href={`/pokemon/${pokemon.id}`} className="hover:underline">
                {pokemon.name}
              </Link>
            ) : (
              pokemon.name
            )}
          </h1>
          {!pokemon.is_default && (
            <p className="text-lg text-zinc-600 dark:text-zinc-400">{formLabel(pokemon.identifier, base)}</p>
          )}
          {pokemon.genus && <p className="text-zinc-500">{pokemon.genus}</p>}
          <div className="flex gap-2">
            {pokemon.types.map((t) => (
              <TypeBadge key={t.id} type={t} />
            ))}
          </div>
          {(pokemon.is_legendary || pokemon.is_mythical || pokemon.is_baby) && (
            <p className="text-xs font-semibold tracking-wide text-amber-600 uppercase dark:text-amber-400">
              {pokemon.is_legendary ? "Legendario" : pokemon.is_mythical ? "Singular" : "Bebé"}
            </p>
          )}
        </div>
      </div>
    </header>
  );
}
