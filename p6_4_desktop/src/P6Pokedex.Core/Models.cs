using System.Text.Json;
using System.Text.Json.Serialization;

namespace P6Pokedex.Core;

// Espejo de los modelos de la API de P6.2 (app/schemas.py → /openapi.json).
// Los nombres JSON son snake_case; la política de JsonDefaults los mapea a PascalCase.
// ContractTests verifica, contra la API real, que no sobre ni falte ningún campo.

public sealed record Ref(int Id, string Identifier, string Name);

public sealed record Sprites(string Default, string Shiny, string OfficialArtwork);

public sealed record Page<T>(IReadOnlyList<T> Items, int Total, int Limit, int Offset);

public sealed record PokemonListItem(
    int Id, string Identifier, string Name, int SpeciesId, bool IsDefault,
    IReadOnlyList<Ref> Types, int BaseTotal, Sprites Sprites);

public sealed record Stat(string Identifier, int BaseStat, int Effort);

public sealed record PokemonAbility(Ref Ability, bool IsHidden, int Slot);

public sealed record Variety(int Id, string Identifier, bool IsDefault);

public sealed record EvolutionNode(
    int SpeciesId, string Identifier, string Name, int? EvolvesFromSpeciesId, int DefaultPokemonId);

public sealed record Matchup(Ref Type, double Multiplier);

public sealed record PokemonDetail(
    int Id, string Identifier, string Name, string? Genus, int SpeciesId, bool IsDefault,
    int Generation, double HeightM, double WeightKg, int? BaseExperience, int CaptureRate,
    double? FemaleRatio, bool IsBaby, bool IsLegendary, bool IsMythical,
    IReadOnlyList<Ref> Types, IReadOnlyList<Stat> Stats, int BaseTotal,
    IReadOnlyList<PokemonAbility> Abilities, IReadOnlyList<Variety> Varieties,
    IReadOnlyList<EvolutionNode> EvolutionChain, IReadOnlyList<Matchup> DefensiveMatchups,
    Sprites Sprites);

public sealed record LearnsetMove(
    Ref Move, Ref Type, string DamageClass, int? Power, int? Accuracy, int? Pp,
    string Method, int Level);

public sealed record Learnset(
    int PokemonId, string VersionGroup, IReadOnlyList<string> AvailableVersionGroups,
    IReadOnlyList<LearnsetMove> Moves);

public sealed record TypeEfficacy(
    IReadOnlyList<Ref> Types, IReadOnlyDictionary<string, IReadOnlyDictionary<string, int>> Factor);

public enum PokemonSort { Dex, Name, BaseTotal }

/// <summary>Parámetros del listado (equivalen a los query params de GET /pokemon).</summary>
public sealed record PokemonQuery(
    string? Q = null, string? Type = null, int? Generation = null, bool IncludeForms = false,
    PokemonSort Sort = PokemonSort.Dex, int Limit = 60, int Offset = 0);

public static class JsonDefaults
{
    public static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        PropertyNameCaseInsensitive = false,
    };

    /// <summary>Variante estricta para los tests de contrato: un campo desconocido es error.</summary>
    public static readonly JsonSerializerOptions Strict = new(Options)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true,
    };
}
