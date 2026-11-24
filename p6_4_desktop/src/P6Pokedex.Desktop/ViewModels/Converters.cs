using Avalonia.Data.Converters;
using Avalonia.Media;

namespace P6Pokedex.Desktop.ViewModels;

/// <summary>Convertidores simples usados desde XAML con x:Static.</summary>
public static class Converters
{
    public static readonly IValueConverter BoolToBold =
        new FuncValueConverter<bool, FontWeight>(b => b ? FontWeight.Bold : FontWeight.Normal);
}
