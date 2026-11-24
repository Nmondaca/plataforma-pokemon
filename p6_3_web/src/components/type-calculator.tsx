"use client";

import { useState } from "react";

import type { Ref, TypeEfficacy } from "@/lib/api/types";
import { TYPE_COLORS, multiplierLabel } from "@/lib/format";

import { TypeBadge } from "./type-badge";

/**
 * Calculadora defensiva: elige 1 o 2 tipos y muestra qué recibe de cada tipo atacante.
 * Corre entera en el navegador con la matriz que ya viene en la página (sin más peticiones).
 */
export function TypeCalculator({ efficacy }: { efficacy: TypeEfficacy }) {
  const [selected, setSelected] = useState<string[]>(["fire", "flying"]);

  function toggle(identifier: string) {
    setSelected((prev) =>
      prev.includes(identifier)
        ? prev.filter((t) => t !== identifier)
        : [...prev, identifier].slice(-2), // máximo 2: el más antiguo sale
    );
  }

  const results = efficacy.types
    .map((attacker) => ({
      type: attacker,
      multiplier: selected.reduce(
        (acc, def) => acc * (efficacy.factor[attacker.identifier][def] / 100),
        1,
      ),
    }))
    .filter((r) => selected.length > 0 && r.multiplier !== 1)
    .sort((a, b) => b.multiplier - a.multiplier);

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap gap-2">
        {efficacy.types.map((t) => {
          const active = selected.includes(t.identifier);
          const color = TYPE_COLORS[t.identifier];
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => toggle(t.identifier)}
              aria-pressed={active}
              className="rounded-full border-2 px-3 py-1 text-xs font-semibold uppercase transition"
              style={
                active
                  ? { backgroundColor: color.bg, color: color.fg, borderColor: color.bg }
                  : { borderColor: color.bg, color: "inherit" }
              }
            >
              {t.name}
            </button>
          );
        })}
      </div>
      {selected.length === 0 ? (
        <p className="text-sm text-zinc-500">Selecciona uno o dos tipos.</p>
      ) : (
        <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-4">
          {results.map((r) => (
            <li
              key={r.type.id}
              className="flex items-center justify-between rounded-lg border border-zinc-200 px-3 py-2 dark:border-zinc-800"
            >
              <TypeBadge type={r.type as Ref} size="sm" />
              <span
                className={`font-mono font-bold ${
                  r.multiplier > 1 ? "text-red-600 dark:text-red-400" : "text-emerald-600 dark:text-emerald-400"
                }`}
              >
                {multiplierLabel(r.multiplier)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
