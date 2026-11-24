import "server-only";

import { cacheLife, cacheTag } from "next/cache";

import { api } from "./api/client";
import type {
  Learnset,
  PokemonDetail,
  PokemonPage,
  Ref,
  TypeEfficacy,
} from "./api/types";

/**
 * Acceso a datos con caché explícito ('use cache').
 *
 * Los datos de Pokémon solo cambian cuando se recarga la base (P6.1), así que se cachean
 * por días. La etiqueta "pokeapi" permite invalidarlos todos de una vez con revalidateTag.
 * Los argumentos de cada función forman parte de la clave del caché.
 */

const LANG = "es";
export const PAGE_SIZE = 48;
const TAG = "pokeapi";

export type PokemonSort = "dex" | "name" | "base_total";

export interface PokemonQuery {
  q?: string;
  type?: string;
  generation?: number;
  includeForms?: boolean;
  sort?: PokemonSort;
  page?: number;
}

class ApiError extends Error {
  constructor(endpoint: string, status: number) {
    super(`La API respondió ${status} en ${endpoint}`);
  }
}

/** Listado paginado. Devuelve null si un filtro no existe (p. ej. un tipo inválido). */
export async function getPokemonPage(query: PokemonQuery): Promise<PokemonPage | null> {
  "use cache";
  cacheLife("days");
  cacheTag(TAG);
  const page = Math.max(1, query.page ?? 1);
  const { data, response } = await api.GET("/pokemon", {
    params: {
      query: {
        q: query.q || undefined,
        type: query.type || undefined,
        generation: query.generation,
        include_forms: query.includeForms ?? false,
        sort: query.sort ?? "dex",
        limit: PAGE_SIZE,
        offset: (page - 1) * PAGE_SIZE,
        lang: LANG,
      },
    },
  });
  if (response.status === 404) return null;
  if (!data) throw new ApiError("/pokemon", response.status);
  return data;
}

export async function getPokemon(key: string): Promise<PokemonDetail | null> {
  "use cache";
  cacheLife("days");
  cacheTag(TAG);
  const { data, response } = await api.GET("/pokemon/{key}", {
    params: { path: { key }, query: { lang: LANG } },
  });
  if (response.status === 404) return null;
  if (!data) throw new ApiError(`/pokemon/${key}`, response.status);
  return data;
}

export async function getLearnset(key: string, versionGroup?: string): Promise<Learnset | null> {
  "use cache";
  cacheLife("days");
  cacheTag(TAG);
  const { data, response } = await api.GET("/pokemon/{key}/moves", {
    params: { path: { key }, query: { lang: LANG, version_group: versionGroup } },
  });
  if (response.status === 404) return null;
  if (!data) throw new ApiError(`/pokemon/${key}/moves`, response.status);
  return data;
}

export async function getTypes(): Promise<Ref[]> {
  "use cache";
  cacheLife("days");
  cacheTag(TAG);
  const { data, response } = await api.GET("/types", { params: { query: { lang: LANG } } });
  if (!data) throw new ApiError("/types", response.status);
  return data;
}

export async function getEfficacy(): Promise<TypeEfficacy> {
  "use cache";
  cacheLife("days");
  cacheTag(TAG);
  const { data, response } = await api.GET("/types/efficacy", {
    params: { query: { lang: LANG } },
  });
  if (!data) throw new ApiError("/types/efficacy", response.status);
  return data;
}
