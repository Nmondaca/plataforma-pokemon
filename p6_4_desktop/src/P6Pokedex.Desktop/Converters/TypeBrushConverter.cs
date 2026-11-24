using System;
using System.Collections.Generic;
using System.Globalization;
using Avalonia.Data.Converters;
using Avalonia.Media;
using Avalonia.Media.Immutable;

namespace P6Pokedex.Desktop.Converters;

/// <summary>
/// Identificador de tipo ("fire") → pincel de fondo o de texto. Misma paleta propia que la web
/// (p6_3_web/src/lib/format.ts) para que las tres Pokédex se vean coherentes.
/// </summary>
public sealed class TypeBrushConverter : IValueConverter
{
    /// <summary>true = devuelve el color del texto en vez del fondo.</summary>
    public bool Foreground { get; set; }

    private static readonly Dictionary<string, (string Bg, string Fg)> Colors = new()
    {
        ["normal"] = ("#9a9a85", "#ffffff"), ["fighting"] = ("#b5402f", "#ffffff"),
        ["flying"] = ("#7f8fd9", "#ffffff"), ["poison"] = ("#8c4a9c", "#ffffff"),
        ["ground"] = ("#c9a54f", "#2b2110"), ["rock"] = ("#a8933f", "#ffffff"),
        ["bug"] = ("#8ba12b", "#ffffff"), ["ghost"] = ("#5d5199", "#ffffff"),
        ["steel"] = ("#8e9cad", "#ffffff"), ["fire"] = ("#e5662e", "#ffffff"),
        ["water"] = ("#3f88e0", "#ffffff"), ["grass"] = ("#4ea64a", "#ffffff"),
        ["electric"] = ("#f2c12e", "#2b2408"), ["psychic"] = ("#e9557f", "#ffffff"),
        ["ice"] = ("#6cc4cf", "#10302f"), ["dragon"] = ("#5a4fd6", "#ffffff"),
        ["dark"] = ("#5a4a40", "#ffffff"), ["fairy"] = ("#df8ac6", "#3a1631"),
    };

    private static readonly Dictionary<string, IBrush> Cache = new();

    public static IBrush Brush(string? identifier, bool foreground = false)
    {
        var (bg, fg) = identifier is not null && Colors.TryGetValue(identifier, out var c) ? c : ("#777777", "#ffffff");
        var hex = foreground ? fg : bg;
        if (!Cache.TryGetValue(hex, out var brush))
        {
            brush = new ImmutableSolidColorBrush(Color.Parse(hex));
            Cache[hex] = brush;
        }
        return brush;
    }

    public object Convert(object? value, Type targetType, object? parameter, CultureInfo culture) =>
        Brush(value as string, Foreground);

    public object ConvertBack(object? value, Type targetType, object? parameter, CultureInfo culture) =>
        throw new NotSupportedException();
}
