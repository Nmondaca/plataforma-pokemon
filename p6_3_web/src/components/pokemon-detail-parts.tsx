import Link from "next/link";

import type { Matchup, PokemonDetail } from "@/lib/api/types";
import { STAT_LABELS, formLabel, multiplierLabel } from "@/lib/format";

import { TypeBadge } from "./type-badge";

const MAX_STAT = 255;

function statColor(value: number): string {
  if (value < 50) return "bg-red-500";
  if (value < 80) return "bg-orange-400";
  if (value < 100) return "bg-yellow-400";
  if (value < 130) return "bg-lime-500";
  return "bg-emerald-500";
}

export function StatBars({ stats, total }: { stats: PokemonDetail["stats"]; total: number }) {
  return (
    <dl className="grid grid-cols-[6rem_2.5rem_1fr] items-center gap-x-3 gap-y-2 text-sm">
      {stats.map((s) => (
        <div key={s.identifier} className="contents">
          <dt className="text-zinc-500">{STAT_LABELS[s.identifier] ?? s.identifier}</dt>
          <dd className="text-right font-mono font-semibold">{s.base_stat}</dd>
          <dd className="h-2.5 overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
            <div
              className={`h-full rounded-full ${statColor(s.base_stat)}`}
              style={{ width: `${(s.base_stat / MAX_STAT) * 100}%` }}
            />
          </dd>
        </div>
      ))}
      <dt className="font-semibold">Total</dt>
      <dd className="text-right font-mono font-bold">{total}</dd>
      <dd />
    </dl>
  );
}

const MATCHUP_GROUPS: { title: string; test: (m: number) => boolean }[] = [
  { title: "Muy débil", test: (m) => m >= 4 },
  { title: "Débil", test: (m) => m === 2 },
  { title: "Resiste", test: (m) => m === 0.5 },
  { title: "Resiste mucho", test: (m) => m > 0 && m <= 0.25 },
  { title: "Inmune", test: (m) => m === 0 },
];

/** Debilidades y resistencias agrupadas (los ×1 se omiten). */
export function MatchupGroups({ matchups }: { matchups: Matchup[] }) {
  return (
    <div className="flex flex-col gap-3">
      {MATCHUP_GROUPS.map(({ title, test }) => {
        const group = matchups.filter((m) => test(m.multiplier));
        if (group.length === 0) return null;
        return (
          <div key={title}>
            <p className="mb-1.5 text-xs font-semibold tracking-wide text-zinc-500 uppercase">
              {title} ({multiplierLabel(group[0].multiplier)})
            </p>
            <div className="flex flex-wrap gap-1.5">
              {group.map((m) => (
                <TypeBadge key={m.type.id} type={m.type} size="sm" />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

/** Cadena evolutiva por etapas (columnas); soporta ramificaciones como la de Eevee. */
export function EvolutionChain({
  chain,
  currentSpeciesId,
}: {
  chain: PokemonDetail["evolution_chain"];
  currentSpeciesId: number;
}) {
  if (chain.length <= 1) {
    return <p className="text-sm text-zinc-500">No evoluciona.</p>;
  }
  const depth = new Map<number, number>();
  const byId = new Map(chain.map((n) => [n.species_id, n]));
  const depthOf = (id: number): number => {
    if (depth.has(id)) return depth.get(id)!;
    const parent = byId.get(id)?.evolves_from_species_id;
    const d = parent && byId.has(parent) ? depthOf(parent) + 1 : 0;
    depth.set(id, d);
    return d;
  };
  const stages: (typeof chain)[] = [];
  for (const node of chain) {
    const d = depthOf(node.species_id);
    (stages[d] ??= []).push(node);
  }

  return (
    <ol className="flex flex-wrap items-center gap-2">
      {stages.map((stage, i) => (
        <li key={i} className="flex items-center gap-2">
          {i > 0 && <span className="text-zinc-400" aria-hidden>→</span>}
          <div className="flex flex-col gap-1">
            {stage.map((n) => (
              <Link
                key={n.species_id}
                href={`/pokemon/${n.default_pokemon_id}`}
                aria-current={n.species_id === currentSpeciesId ? "page" : undefined}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium ${
                  n.species_id === currentSpeciesId
                    ? "bg-red-600 text-white"
                    : "bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-800 dark:hover:bg-zinc-700"
                }`}
              >
                {n.name}
              </Link>
            ))}
          </div>
        </li>
      ))}
    </ol>
  );
}

export function Varieties({ pokemon }: { pokemon: PokemonDetail }) {
  if (pokemon.varieties.length <= 1) return null;
  const base = pokemon.varieties.find((v) => v.is_default)?.identifier ?? pokemon.identifier;
  return (
    <div className="flex flex-wrap gap-2">
      {pokemon.varieties.map((v) => (
        <Link
          key={v.id}
          href={`/pokemon/${v.id}`}
          aria-current={v.id === pokemon.id ? "page" : undefined}
          className={`rounded-full border px-3 py-1 text-sm ${
            v.id === pokemon.id
              ? "border-red-600 bg-red-600 text-white"
              : "border-zinc-300 hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
          }`}
        >
          {formLabel(v.identifier, base)}
        </Link>
      ))}
    </div>
  );
}
