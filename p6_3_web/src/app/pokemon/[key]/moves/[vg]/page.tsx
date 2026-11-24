import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { LearnsetSection } from "@/components/learnset";
import { PokemonHeader } from "@/components/pokemon-header";
import { DetailSkeleton } from "@/components/skeletons";
import { getLearnset, getPokemon } from "@/lib/data";
import { titleCase } from "@/lib/format";

// Con Cache Components hace falta al menos un ejemplo para validar la ruta en el build.
export async function generateStaticParams() {
  return [{ key: "25", vg: "scarlet-violet" }];
}

export async function generateMetadata({
  params,
}: PageProps<"/pokemon/[key]/moves/[vg]">): Promise<Metadata> {
  const { key, vg } = await params;
  const pokemon = await getPokemon(key);
  return { title: pokemon ? `${pokemon.name}: movimientos en ${titleCase(vg)}` : "No encontrado" };
}

export default function LearnsetPage({ params }: PageProps<"/pokemon/[key]/moves/[vg]">) {
  return (
    <Suspense fallback={<DetailSkeleton />}>
      {params.then(({ key, vg }) => (
        <LearnsetView pokemonKey={key} versionGroup={vg} />
      ))}
    </Suspense>
  );
}

async function LearnsetView({ pokemonKey, versionGroup }: { pokemonKey: string; versionGroup: string }) {
  const [pokemon, learnset] = await Promise.all([
    getPokemon(pokemonKey),
    getLearnset(pokemonKey, versionGroup),
  ]);
  if (!pokemon || !learnset) notFound();

  return (
    <div className="flex flex-col gap-6">
      <PokemonHeader pokemon={pokemon} compact />
      <section className="rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
        <h2 className="mb-4 text-lg font-semibold">Movimientos en {titleCase(versionGroup)}</h2>
        <LearnsetSection learnset={learnset} pokemonId={pokemon.id} />
      </section>
    </div>
  );
}
