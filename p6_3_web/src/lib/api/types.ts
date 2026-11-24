import type { components } from "./schema";

/** Alias legibles de los modelos de la API (generados desde OpenAPI). */
type Schemas = components["schemas"];

export type Ref = Schemas["Ref"];
export type PokemonListItem = Schemas["PokemonListItem"];
export type PokemonPage = Schemas["Page_PokemonListItem_"];
export type PokemonDetail = Schemas["PokemonDetail"];
export type Learnset = Schemas["Learnset"];
export type LearnsetMove = Schemas["LearnsetMove"];
export type Matchup = Schemas["Matchup"];
export type TypeEfficacy = Schemas["TypeEfficacy"];
export type VersionGroup = Schemas["VersionGroup"];
