using P6Pokedex.Core;

namespace P6Pokedex.Tests;

public class PresentationTests
{
    [Fact]
    public void Formats_dex_number_and_form_labels()
    {
        Assert.Equal("#0025", Presentation.DexNumber(25));
        Assert.Equal("Mega X", Presentation.FormLabel("charizard-mega-x", "charizard"));
        Assert.Equal("Forma base", Presentation.FormLabel("charizard", "charizard"));
        Assert.Equal("Scarlet Violet", Presentation.TitleCase("scarlet-violet"));
    }

    [Theory]
    [InlineData(0, "×0")]
    [InlineData(0.25, "×¼")]
    [InlineData(0.5, "×½")]
    [InlineData(4, "×4")]
    public void Multiplier_labels(double m, string label) =>
        Assert.Equal(label, Presentation.MultiplierLabel(m));

    private static Ref T(int id, string identifier) => new(id, identifier, identifier);

    [Fact]
    public void Groups_matchups_skipping_neutral()
    {
        var groups = Presentation.GroupMatchups([
            new Matchup(T(6, "rock"), 4), new Matchup(T(11, "water"), 2),
            new Matchup(T(1, "normal"), 1), new Matchup(T(12, "grass"), 0.25),
            new Matchup(T(5, "ground"), 0),
        ]);
        Assert.Equal(["Muy débil", "Débil", "Resiste mucho", "Inmune"], groups.Select(g => g.Title));
    }

    [Fact]
    public void Evolution_stages_support_branching()
    {
        // Eevee (133) → Vaporeon (134), Jolteon (135), Flareon (136)
        var chain = new List<EvolutionNode>
        {
            new(134, "vaporeon", "Vaporeon", 133, 134),
            new(133, "eevee", "Eevee", null, 133),
            new(135, "jolteon", "Jolteon", 133, 135),
            new(136, "flareon", "Flareon", 133, 136),
        };
        var stages = Presentation.EvolutionStages(chain);
        Assert.Equal(2, stages.Count);
        Assert.Equal(["eevee"], stages[0].Select(n => n.Identifier));
        Assert.Equal(3, stages[1].Count);
    }
}
