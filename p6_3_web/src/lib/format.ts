/** Utilidades de presentación (sin dependencias de servidor: se usan también en el cliente). */

export function dexNumber(speciesId: number): string {
  return `#${String(speciesId).padStart(4, "0")}`;
}

/** "charizard-mega-x" → "Charizard Mega X" */
export function titleCase(identifier: string): string {
  return identifier
    .split("-")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

/** Nombre visible de una forma: "charizard-mega-x" con base "charizard" → "Mega X". */
export function formLabel(identifier: string, baseIdentifier: string): string {
  if (identifier === baseIdentifier) return "Forma base";
  const suffix = identifier.startsWith(`${baseIdentifier}-`)
    ? identifier.slice(baseIdentifier.length + 1)
    : identifier;
  return titleCase(suffix);
}

export const STAT_LABELS: Record<string, string> = {
  hp: "PS",
  attack: "Ataque",
  defense: "Defensa",
  "special-attack": "At. Esp.",
  "special-defense": "Def. Esp.",
  speed: "Velocidad",
};

export const DAMAGE_CLASS_LABELS: Record<string, string> = {
  physical: "Físico",
  special: "Especial",
  status: "Estado",
};

export const LEARN_METHOD_LABELS: Record<string, string> = {
  "level-up": "Por nivel",
  machine: "MT / MO",
  egg: "Huevo",
  tutor: "Tutor",
  "form-change": "Cambio de forma",
};

export function multiplierLabel(m: number): string {
  if (m === 0) return "×0";
  if (m === 0.25) return "×¼";
  if (m === 0.5) return "×½";
  return `×${m}`;
}

/** Colores propios por tipo (fondo y texto con contraste suficiente). */
export const TYPE_COLORS: Record<string, { bg: string; fg: string }> = {
  normal: { bg: "#9a9a85", fg: "#ffffff" },
  fighting: { bg: "#b5402f", fg: "#ffffff" },
  flying: { bg: "#7f8fd9", fg: "#ffffff" },
  poison: { bg: "#8c4a9c", fg: "#ffffff" },
  ground: { bg: "#c9a54f", fg: "#2b2110" },
  rock: { bg: "#a8933f", fg: "#ffffff" },
  bug: { bg: "#8ba12b", fg: "#ffffff" },
  ghost: { bg: "#5d5199", fg: "#ffffff" },
  steel: { bg: "#8e9cad", fg: "#ffffff" },
  fire: { bg: "#e5662e", fg: "#ffffff" },
  water: { bg: "#3f88e0", fg: "#ffffff" },
  grass: { bg: "#4ea64a", fg: "#ffffff" },
  electric: { bg: "#f2c12e", fg: "#2b2408" },
  psychic: { bg: "#e9557f", fg: "#ffffff" },
  ice: { bg: "#6cc4cf", fg: "#10302f" },
  dragon: { bg: "#5a4fd6", fg: "#ffffff" },
  dark: { bg: "#5a4a40", fg: "#ffffff" },
  fairy: { bg: "#df8ac6", fg: "#3a1631" },
};
