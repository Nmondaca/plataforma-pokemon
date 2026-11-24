using P6Pokedex.Core;

namespace P6Pokedex.Tests;

public class SnapshotSourceTests
{
    [SkippableFact]
    public async Task Fuzzy_search_finds_pikachu()
    {
        var page = await TestEnv.RequireSnapshot().ListPokemonAsync(new PokemonQuery(Q: "pikachuu"));
        Assert.Equal("pikachu", page.Items[0].Identifier);
    }

    [SkippableFact]
    public async Task Lists_one_default_variety_per_species_in_dex_order()
    {
        var page = await TestEnv.RequireSnapshot().ListPokemonAsync(new PokemonQuery(Limit: 3));
        Assert.Equal(1025, page.Total);
        Assert.Equal(["bulbasaur", "ivysaur", "venusaur"], page.Items.Select(p => p.Identifier));
    }

    [SkippableFact]
    public async Task Filters_by_type_and_generation()
    {
        var page = await TestEnv.RequireSnapshot().ListPokemonAsync(
            new PokemonQuery(Type: "fire", Generation: 1, Limit: 100));
        Assert.Contains(page.Items, p => p.Identifier == "charmander");
        Assert.All(page.Items, p => Assert.Contains(p.Types, t => t.Identifier == "fire"));
    }

    [SkippableFact]
    public async Task Detail_by_id_or_identifier()
    {
        var source = TestEnv.RequireSnapshot();
        var byId = await source.GetPokemonAsync("6");
        var byName = await source.GetPokemonAsync("Charizard");
        Assert.NotNull(byId);
        Assert.Equal(byId!.Id, byName!.Id);
        Assert.Equal("Pokémon Llama", byId.Genus);
        Assert.Null(await source.GetPokemonAsync("missingno"));
    }

    [SkippableFact]
    public async Task Learnset_defaults_to_latest_game_and_contains_earthquake()
    {
        var learnset = await TestEnv.RequireSnapshot().GetLearnsetAsync("garchomp");
        Assert.NotNull(learnset);
        Assert.Equal(learnset!.AvailableVersionGroups[0], learnset.VersionGroup);
        Assert.Contains(learnset.Moves, m => m.Move.Identifier == "earthquake");
    }

    [SkippableFact]
    public async Task Learnset_in_unknown_game_is_null()
    {
        Assert.Null(await TestEnv.RequireSnapshot().GetLearnsetAsync("garchomp", "red-blue"));
    }
}
