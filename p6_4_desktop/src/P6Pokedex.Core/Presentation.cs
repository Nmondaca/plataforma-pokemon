namespace P6Pokedex.Core;

/// <summary>
/// Lógica de presentación sin dependencias de UI (testeable): equivale a src/lib/format.ts
/// y a pokemon-detail-parts.tsx de la web.
/// </summary>
public static class Presentation
{
    public static string DexNumber(int speciesId) => $"#{speciesId:D4}";

    /// <summary>"charizard-mega-x" → "Charizard Mega X"</summary>
    public static string TitleCase(string identifier) =>
        string.Join(' ', identifier.Split('-', StringSplitOptions.RemoveEmptyEntries)
            .Select(w => char.ToUpperInvariant(w[0]) + w[1..]));

    /// <summary>"charizard-mega-x" con base "charizard" → "Mega X".</summary>
    public static string FormLabel(string identifier, string baseIdentifier)
    {
        if (identifier == baseIdentifier) return "Forma base";
        var prefix = baseIdentifier + "-";
        return TitleCase(identifier.StartsWith(prefix, StringComparison.Ordinal) ? identifier[prefix.Length..] : identifier);
    }

    public static readonly IReadOnlyDictionary<string, string> StatLabels = new Dictionary<string, string>
    {
        ["hp"] = "PS", ["attack"] = "Ataque", ["defense"] = "Defensa",
        ["special-attack"] = "At. Esp.", ["special-defense"] = "Def. Esp.", ["speed"] = "Velocidad",
    };

    public static readonly IReadOnlyDictionary<string, string> DamageClassLabels = new Dictionary<string, string>
    {
        ["physical"] = "Físico", ["special"] = "Especial", ["status"] = "Estado",
    };

    public static readonly IReadOnlyDictionary<string, string> LearnMethodLabels = new Dictionary<string, string>
    {
        ["level-up"] = "Por nivel", ["machine"] = "MT / MO", ["egg"] = "Huevo", ["tutor"] = "Tutor",
        ["form-change"] = "Cambio de forma",
    };

    public static string MultiplierLabel(double m) => m switch
    {
        0 => "×0",
        0.25 => "×¼",
        0.5 => "×½",
        _ => $"×{m:0.##}",
    };

    public sealed record MatchupGroup(string Title, double Multiplier, IReadOnlyList<Ref> Types);

    /// <summary>Debilidades y resistencias agrupadas (×1 se omite), de más a menos dañino.</summary>
    public static IReadOnlyList<MatchupGroup> GroupMatchups(IEnumerable<Matchup> matchups)
    {
        (string Title, Func<double, bool> Test)[] groups =
        [
            ("Muy débil", m => m >= 4),
            ("Débil", m => m == 2),
            ("Resiste", m => m == 0.5),
            ("Resiste mucho", m => m is > 0 and <= 0.25),
            ("Inmune", m => m == 0),
        ];
        var list = matchups.ToList();
        return groups
            .Select(g => (g.Title, Items: list.Where(m => g.Test(m.Multiplier)).ToList()))
            .Where(g => g.Items.Count > 0)
            .Select(g => new MatchupGroup(g.Title, g.Items[0].Multiplier, g.Items.Select(m => m.Type).ToList()))
            .ToList();
    }

    /// <summary>
    /// Agrupa la cadena evolutiva por etapas (profundidad desde la especie base).
    /// Eevee → [[Eevee], [Vaporeon, Jolteon, ... Sylveon]].
    /// </summary>
    public static IReadOnlyList<IReadOnlyList<EvolutionNode>> EvolutionStages(IReadOnlyList<EvolutionNode> chain)
    {
        var byId = chain.ToDictionary(n => n.SpeciesId);
        var depth = new Dictionary<int, int>();

        int DepthOf(int id)
        {
            if (depth.TryGetValue(id, out var d)) return d;
            var parent = byId[id].EvolvesFromSpeciesId;
            d = parent is { } p && byId.ContainsKey(p) ? DepthOf(p) + 1 : 0;
            depth[id] = d;
            return d;
        }

        return chain
            .GroupBy(n => DepthOf(n.SpeciesId))
            .OrderBy(g => g.Key)
            .Select(g => (IReadOnlyList<EvolutionNode>)g.ToList())
            .ToList();
    }

    /// <summary>Multiplicador defensivo de una combinación de tipos (calculadora de tipos).</summary>
    public static double DefensiveMultiplier(TypeEfficacy efficacy, string attacking, IEnumerable<string> defending) =>
        defending.Aggregate(1.0, (acc, d) => acc * efficacy.Factor[attacking][d] / 100.0);
}
