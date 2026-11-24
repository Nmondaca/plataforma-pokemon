using System.Text.Json;
using P6Pokedex.Core;

namespace P6Pokedex.Tests;

/// <summary>
/// Contrato con la API real (P6.2). Los modelos C# se escribieron a mano, así que estos tests
/// los deserializan en modo ESTRICTO (campo desconocido = error) para detectar desalineaciones.
/// Además comparan la fuente offline con la online: deben devolver lo mismo.
/// </summary>
public class ContractTests
{
    [SkippableTheory]
    [InlineData("pokemon?lang=es&include_forms=true&limit=200", typeof(Page<PokemonListItem>))]
    [InlineData("pokemon/6?lang=es", typeof(PokemonDetail))]
    [InlineData("pokemon/10034?lang=es", typeof(PokemonDetail))]
    [InlineData("pokemon/445/moves?lang=es", typeof(Learnset))]
    [InlineData("types/efficacy?lang=es", typeof(TypeEfficacy))]
    [InlineData("types?lang=es", typeof(List<Ref>))]
    public async Task Models_match_api_responses_exactly(string url, Type model)
    {
        await TestEnv.RequireApiAsync();
        using var http = TestEnv.NewHttp();
        var json = await http.GetStringAsync(url);
        Assert.NotNull(JsonSerializer.Deserialize(json, model, JsonDefaults.Strict));
    }

    [SkippableTheory]
    [InlineData("pikachuu", null, null)]
    [InlineData("char", null, null)]
    [InlineData(null, "dragon", 4)]
    [InlineData("glurak", null, null)]
    [InlineData(null, null, null)]
    [InlineData(null, "fire", null, PokemonSort.Name)]
    public async Task Offline_search_matches_online(
        string? q, string? type, int? generation, PokemonSort sort = PokemonSort.Dex)
    {
        var api = await TestEnv.RequireApiAsync();
        var snapshot = TestEnv.RequireSnapshot();
        var query = new PokemonQuery(Q: q, Type: type, Generation: generation, Sort: sort, Limit: 100);

        var online = await api.ListPokemonAsync(query);
        var offline = await snapshot.ListPokemonAsync(query);

        Assert.Equal(online.Total, offline.Total);
        Assert.Equal(online.Items.Select(p => p.Id), offline.Items.Select(p => p.Id));
    }

    [SkippableTheory]
    [InlineData("garchomp", null)]
    [InlineData("pikachu", "scarlet-violet")]
    [InlineData("mew", "red-blue")]
    [InlineData("garchomp", "scarlet-violet")] // nombres con tilde: orden de diccionario en ambos
    public async Task Offline_learnset_matches_online(string key, string? versionGroup)
    {
        var api = await TestEnv.RequireApiAsync();
        var online = await api.GetLearnsetAsync(key, versionGroup);
        var offline = await TestEnv.RequireSnapshot().GetLearnsetAsync(key, versionGroup);

        Assert.Equal(online!.VersionGroup, offline!.VersionGroup);
        Assert.Equal(online.AvailableVersionGroups, offline.AvailableVersionGroups);
        Assert.Equal(
            online.Moves.Select(m => (m.Move.Id, m.Method, m.Level)),
            offline.Moves.Select(m => (m.Move.Id, m.Method, m.Level)));
    }
}
