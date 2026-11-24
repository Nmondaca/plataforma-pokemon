using P6Pokedex.Core;

namespace P6Pokedex.Tests;

public class TrigramTests
{
    [Theory]
    // Valor calculado por Postgres: SELECT similarity('Pikachu', 'pikachuu') → 0.7
    [InlineData("Pikachu", "pikachuu", 0.7)]
    [InlineData("Pikachu", "pikachu", 1.0)]
    [InlineData("abc", "xyz", 0.0)]
    public void Similarity_matches_pg_trgm(string a, string b, double expected) =>
        Assert.Equal(expected, Trigram.Similarity(a, b), precision: 4);

    [Fact]
    public void Trigrams_pad_each_word_like_pg_trgm()
    {
        // SELECT show_trgm('Mr. Mime') en Postgres
        Assert.Equal(
            new HashSet<string> { "  m", " mi", " mr", "ime", "me ", "mim", "mr " },
            Trigram.Trigrams("Mr. Mime"));
    }

    [Fact]
    public void Empty_text_has_no_similarity() => Assert.Equal(0, Trigram.Similarity("", "pikachu"));
}
