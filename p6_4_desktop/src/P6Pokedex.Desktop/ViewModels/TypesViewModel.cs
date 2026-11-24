using Avalonia.Media;
using Avalonia.Media.Immutable;
using CommunityToolkit.Mvvm.ComponentModel;
using P6Pokedex.Core;

namespace P6Pokedex.Desktop.ViewModels;

/// <summary>Tabla de tipos: calculadora defensiva (1 o 2 tipos) y matriz 18×18.</summary>
public partial class TypesViewModel(IPokedexSource source) : ViewModelBase
{
    private TypeEfficacy? _efficacy;
    private readonly List<TypeToggle> _selectionOrder = [];

    [ObservableProperty] public partial IReadOnlyList<TypeToggle> Toggles { get; set; } = [];
    [ObservableProperty] public partial IReadOnlyList<MatchupResult> Results { get; set; } = [];
    [ObservableProperty] public partial IReadOnlyList<MatrixHeader> Columns { get; set; } = [];
    [ObservableProperty] public partial IReadOnlyList<MatrixRow> Matrix { get; set; } = [];
    [ObservableProperty] public partial string? Error { get; set; }

    public async Task InitializeAsync()
    {
        try
        {
            _efficacy = await source.GetEfficacyAsync();
        }
        catch (Exception e) when (e is HttpRequestException or InvalidOperationException)
        {
            Error = e.Message;
            return;
        }
        Columns = _efficacy.Types.Select(t => new MatrixHeader(t)).ToList();
        Matrix = _efficacy.Types.Select(a => new MatrixRow(a,
            _efficacy.Types.Select(d => MatrixCell.For(a, d, _efficacy.Factor[a.Identifier][d.Identifier])).ToList()))
            .ToList();
        Toggles = _efficacy.Types.Select(t => new TypeToggle(t, OnToggled)).ToList();
        foreach (var initial in new[] { "fire", "flying" })
            Toggles.First(t => t.Type.Identifier == initial).IsSelected = true;
    }

    /// <summary>Máximo 2 tipos: al elegir un tercero sale el más antiguo.</summary>
    private void OnToggled(TypeToggle toggle)
    {
        if (toggle.IsSelected)
        {
            _selectionOrder.Add(toggle);
            if (_selectionOrder.Count > 2) _selectionOrder[0].IsSelected = false;
        }
        else
        {
            _selectionOrder.Remove(toggle);
        }
        Recalculate();
    }

    private void Recalculate()
    {
        if (_efficacy is null) return;
        var defending = _selectionOrder.Select(t => t.Type.Identifier).ToList();
        Results = defending.Count == 0 ? [] : _efficacy.Types
            .Select(a => new MatchupResult(a, Presentation.DefensiveMultiplier(_efficacy, a.Identifier, defending)))
            .Where(r => r.Multiplier != 1)
            .OrderByDescending(r => r.Multiplier)
            .ToList();
    }
}

public partial class TypeToggle(Ref type, Action<TypeToggle> onChanged) : ObservableObject
{
    public Ref Type => type;

    [ObservableProperty] public partial bool IsSelected { get; set; }

    partial void OnIsSelectedChanged(bool value) => onChanged(this);
}

public sealed record MatchupResult(Ref Type, double Multiplier)
{
    public string Label => Presentation.MultiplierLabel(Multiplier);
    public IBrush LabelBrush => Multiplier > 1 ? Brushes.IndianRed : Brushes.MediumSeaGreen;
}

/// <summary>Cabecera de columna: abreviatura de 3 letras ("Fue", "Agu"...) con el color del tipo.</summary>
public sealed record MatrixHeader(Ref Type)
{
    public string Short => Type.Name.Length > 3 ? Type.Name[..3] : Type.Name;
}

public sealed record MatrixRow(Ref Attacker, IReadOnlyList<MatrixCell> Cells);

public sealed record MatrixCell(string Label, IBrush Background, IBrush Foreground, string Tooltip)
{
    public static MatrixCell For(Ref attacker, Ref defender, int factor)
    {
        var tooltip = $"{attacker.Name} → {defender.Name}: ×{factor / 100.0:0.##}";
        return factor switch
        {
            0 => new("0", Brushes.Black, Brushes.White, tooltip),
            50 => new("½", new ImmutableSolidColorBrush(Color.Parse("#f3c4c4")), new ImmutableSolidColorBrush(Color.Parse("#7a1d1d")), tooltip),
            200 => new("2", new ImmutableSolidColorBrush(Color.Parse("#8fdcb0")), new ImmutableSolidColorBrush(Color.Parse("#0b3d22")), tooltip),
            _ => new("", Brushes.Transparent, Brushes.Transparent, tooltip),
        };
    }
}
