import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { LearnsetSection } from "@/components/learnset";
import {
  EvolutionChain,
  MatchupGroups,
  StatBars,
  Varieties,
} from "@/components/pokemon-detail-parts";
import { PokemonHeader } from "@/components/pokemon-header";
import { DetailSkeleton } from "@/components/skeletons";
import { getLearnset, getPokemon } from "@/lib/data";

const PRERENDERED = 151; // Gen 1 se genera en el build; el resto, en la primera visita (ISR).

export async function generateStaticParams() {
  return Array.from({ length: PRERENDERED }, (_, i) => ({ key: String(i + 1) }));
}

export async function generateMetadata({ params }: PageProps<"/pokemon/[key]">): Promise<Metadata> {
  const { key } = await params;
  const pokemon = await getPokemon(key);
  return pokemon
    ? { title: pokemon.name, description: `${pokemon.name}: tipos, estadísticas, debilidades y movimientos.` }
    : { title: "No encontrado" };
}

export default function PokemonPage({ params }: PageProps<"/pokemon/[key]">) {
  return (
    <Suspense fallback={<DetailSkeleton />}>
      {params.then(({ key }) => (
        <PokemonView pokemonKey={key} />
      ))}
    </Suspense>
  );
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
      <h2 className="mb-4 text-lg font-semibold">{title}</h2>
      {children}
    </section>
  );
}

async function PokemonView({ pokemonKey }: { pokemonKey: string }) {
  const [pokemon, learnset] = await Promise.all([getPokemon(pokemonKey), getLearnset(pokemonKey)]);
  if (!pokemon) notFound();

  const female = pokemon.female_ratio;
  const facts: [string, string][] = [
    ["Altura", `${pokemon.height_m.toLocaleString("es")} m`],
    ["Peso", `${pokemon.weight_kg.toLocaleString("es")} kg`],
    ["Generación", String(pokemon.generation)],
    ["Ratio de captura", String(pokemon.capture_rate)],
    [
      "Género",
      female === null || female === undefined
        ? "Sin género"
        : `${(100 - female * 100).toLocaleString("es")}% ♂ · ${(female * 100).toLocaleString("es")}% ♀`,
    ],
  ];

  return (
    <div className="flex flex-col gap-6">
      <PokemonHeader pokemon={pokemon} />
      <Varieties pokemon={pokemon} />
      <div className="grid gap-6 md:grid-cols-2">
        <Card title="Estadísticas base">
          <StatBars stats={pokemon.stats} total={pokemon.base_total} />
        </Card>
        <Card title="Debilidades y resistencias">
          <MatchupGroups matchups={pokemon.defensive_matchups} />
        </Card>
        <Card title="Datos">
          <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
            {facts.map(([label, value]) => (
              <div key={label} className="contents">
                <dt className="text-zinc-500">{label}</dt>
                <dd className="font-medium">{value}</dd>
              </div>
            ))}
          </dl>
        </Card>
        <Card title="Habilidades">
          <ul className="flex flex-col gap-2 text-sm">
            {pokemon.abilities.map((a) => (
              <li key={a.slot} className="flex items-center gap-2">
                <span className="font-medium">{a.ability.name}</span>
                {a.is_hidden && (
                  <span className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs text-zinc-500 dark:bg-zinc-800">
                    oculta
                  </span>
                )}
              </li>
            ))}
          </ul>
        </Card>
      </div>
      <Card title="Cadena evolutiva">
        <EvolutionChain chain={pokemon.evolution_chain} currentSpeciesId={pokemon.species_id} />
      </Card>
      <Card title="Movimientos">
        {learnset ? (
          <LearnsetSection learnset={learnset} pokemonId={pokemon.id} />
        ) : (
          <p className="text-sm text-zinc-500">Sin datos.</p>
        )}
      </Card>
    </div>
  );
}
