import type { Learnset } from "@/lib/api/types";
import { DAMAGE_CLASS_LABELS, LEARN_METHOD_LABELS, titleCase } from "@/lib/format";

import { TypeBadge } from "./type-badge";
import { VersionGroupSelect } from "./version-group-select";

/** Movimientos aprendibles en un juego, agrupados por método (nivel, MT, huevo, tutor...). */
export function LearnsetSection({ learnset, pokemonId }: { learnset: Learnset; pokemonId: number }) {
  if (learnset.moves.length === 0) {
    return <p className="text-sm text-zinc-500">No hay datos de movimientos.</p>;
  }
  const methods = [...new Set(learnset.moves.map((m) => m.method))];

  return (
    <div className="flex flex-col gap-6">
      <VersionGroupSelect
        pokemonId={pokemonId}
        current={learnset.version_group}
        options={learnset.available_version_groups}
      />
      {methods.map((method) => {
        const moves = learnset.moves.filter((m) => m.method === method);
        return (
          <section key={method}>
            <h3 className="mb-2 font-semibold">
              {LEARN_METHOD_LABELS[method] ?? titleCase(method)}{" "}
              <span className="font-normal text-zinc-500">({moves.length})</span>
            </h3>
            <div className="overflow-x-auto rounded-xl border border-zinc-200 dark:border-zinc-800">
              <table className="w-full min-w-[36rem] text-left text-sm">
                <thead className="bg-zinc-50 text-xs text-zinc-500 uppercase dark:bg-zinc-900">
                  <tr>
                    {method === "level-up" && <th className="px-3 py-2">Nv.</th>}
                    <th className="px-3 py-2">Movimiento</th>
                    <th className="px-3 py-2">Tipo</th>
                    <th className="px-3 py-2">Clase</th>
                    <th className="px-3 py-2 text-right">Potencia</th>
                    <th className="px-3 py-2 text-right">Precisión</th>
                    <th className="px-3 py-2 text-right">PP</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
                  {moves.map((m) => (
                    <tr key={`${m.move.id}-${m.level}`}>
                      {method === "level-up" && (
                        <td className="px-3 py-2 font-mono">{m.level || "—"}</td>
                      )}
                      <td className="px-3 py-2 font-medium">{m.move.name}</td>
                      <td className="px-3 py-2">
                        <TypeBadge type={m.type} size="sm" />
                      </td>
                      <td className="px-3 py-2">
                        {DAMAGE_CLASS_LABELS[m.damage_class] ?? m.damage_class}
                      </td>
                      <td className="px-3 py-2 text-right font-mono">{m.power ?? "—"}</td>
                      <td className="px-3 py-2 text-right font-mono">
                        {m.accuracy ? `${m.accuracy}%` : "—"}
                      </td>
                      <td className="px-3 py-2 text-right font-mono">{m.pp ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        );
      })}
    </div>
  );
}
