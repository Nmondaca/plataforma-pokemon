namespace P6Pokedex.Core;

/// <summary>
/// Similitud por trigramas compatible con la extensión pg_trgm de Postgres, para que la
/// búsqueda offline (snapshot SQLite) se comporte igual que la de la API.
///
/// Igual que pg_trgm: el texto se pasa a minúsculas, se separa en palabras (caracteres
/// alfanuméricos), cada palabra se rellena con dos espacios al inicio y uno al final, y la
/// similitud es |A ∩ B| / |A ∪ B| sobre los conjuntos de trigramas.
/// Ejemplo: similarity("pikachuu", "Pikachu") = 0.7, igual que en Postgres.
/// </summary>
public static class Trigram
{
    /// <summary>Umbral por defecto de pg_trgm (pg_trgm.similarity_threshold).</summary>
    public const double DefaultThreshold = 0.3;

    public static HashSet<string> Trigrams(string text)
    {
        var result = new HashSet<string>(StringComparer.Ordinal);
        foreach (var word in Words(text))
        {
            var padded = "  " + word + " ";
            for (var i = 0; i + 3 <= padded.Length; i++)
                result.Add(padded.Substring(i, 3));
        }
        return result;
    }

    public static double Similarity(string a, string b)
    {
        var ta = Trigrams(a);
        var tb = Trigrams(b);
        if (ta.Count == 0 || tb.Count == 0) return 0;
        var common = ta.Count(tb.Contains);
        return (double)common / (ta.Count + tb.Count - common);
    }

    private static IEnumerable<string> Words(string text)
    {
        var current = new System.Text.StringBuilder();
        foreach (var ch in text.ToLowerInvariant())
        {
            if (char.IsLetterOrDigit(ch))
            {
                current.Append(ch);
            }
            else if (current.Length > 0)
            {
                yield return current.ToString();
                current.Clear();
            }
        }
        if (current.Length > 0) yield return current.ToString();
    }
}
