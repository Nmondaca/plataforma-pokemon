using Avalonia;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using P6Pokedex.Core;
using P6Pokedex.Desktop.Services;
using P6Pokedex.Desktop.ViewModels;
using P6Pokedex.Desktop.Views;

namespace P6Pokedex.Desktop;

public partial class App : Application
{
    public override void Initialize()
    {
        AvaloniaXamlLoader.Load(this);
    }

    public override void OnFrameworkInitializationCompleted()
    {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop)
        {
            var main = CreateMainViewModel();
            desktop.MainWindow = new MainWindow { DataContext = main };
            _ = main.InitializeAsync(desktop.Args ?? []);
        }

        base.OnFrameworkInitializationCompleted();
    }

    /// <summary>
    /// Raíz de composición: aquí se arman las dependencias (sin contenedor DI: son pocas).
    /// Configuración por variables de entorno: P6_API_URL y P6_SNAPSHOT.
    /// </summary>
    private static MainViewModel CreateMainViewModel()
    {
        var apiUrl = Environment.GetEnvironmentVariable("P6_API_URL") ?? "http://localhost:8000/";
        var api = new ApiSource(new HttpClient { BaseAddress = new Uri(apiUrl), Timeout = TimeSpan.FromSeconds(10) });

        var snapshotPath = FindSnapshot();
        var snapshot = snapshotPath is null ? null : new SnapshotSource(snapshotPath);

        var sprites = new SpriteLoader(new HttpClient { Timeout = TimeSpan.FromSeconds(15) }, SpriteLoader.DefaultCacheDir);
        return new MainViewModel(new ResilientSource(api, snapshot), sprites);
    }

    /// <summary>P6_SNAPSHOT, junto al ejecutable, o data/ de P6 subiendo carpetas (desarrollo).</summary>
    private static string? FindSnapshot()
    {
        const string fileName = "pokedex_snapshot.sqlite";
        if (Environment.GetEnvironmentVariable("P6_SNAPSHOT") is { } env && File.Exists(env)) return env;
        var local = Path.Combine(AppContext.BaseDirectory, fileName);
        if (File.Exists(local)) return local;
        for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir is not null; dir = dir.Parent)
        {
            var candidate = Path.Combine(dir.FullName, "data", fileName);
            if (File.Exists(candidate)) return candidate;
        }
        return null;
    }
}
