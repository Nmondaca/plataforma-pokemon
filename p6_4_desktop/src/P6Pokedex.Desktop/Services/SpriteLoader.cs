using System;
using System.Collections.Concurrent;
using System.IO;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Avalonia.Media.Imaging;

namespace P6Pokedex.Desktop.Services;

/// <summary>
/// Descarga el artwork de PokeAPI/sprites con caché en disco (%LOCALAPPDATA%\P6Pokedex\sprites)
/// y en memoria. Así, en modo offline siguen apareciendo las imágenes ya vistas; las que nunca
/// se descargaron muestran un placeholder.
/// </summary>
public sealed class SpriteLoader(HttpClient http, string cacheDir)
{
    private readonly ConcurrentDictionary<string, Bitmap?> _memory = new();
    private readonly SemaphoreSlim _downloads = new(6); // no saturar el servidor de sprites

    public static string DefaultCacheDir => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "P6Pokedex", "sprites");

    public async Task<Bitmap?> LoadAsync(string url, int width, CancellationToken ct = default)
    {
        var key = $"{width}|{url}";
        if (_memory.TryGetValue(key, out var cached)) return cached;

        var bytes = await ReadFromDiskAsync(url, ct) ?? await DownloadAsync(url, ct);
        Bitmap? bitmap = null;
        if (bytes is not null)
        {
            try
            {
                using var stream = new MemoryStream(bytes);
                bitmap = Bitmap.DecodeToWidth(stream, width, BitmapInterpolationMode.HighQuality);
            }
            catch (Exception)
            {
                bitmap = null; // archivo corrupto o formato inesperado: placeholder
            }
        }
        _memory[key] = bitmap;
        return bitmap;
    }

    private string DiskPath(string url)
    {
        var hash = Convert.ToHexString(SHA1.HashData(Encoding.UTF8.GetBytes(url)));
        return Path.Combine(cacheDir, hash + ".png");
    }

    private async Task<byte[]?> ReadFromDiskAsync(string url, CancellationToken ct)
    {
        var path = DiskPath(url);
        return File.Exists(path) ? await File.ReadAllBytesAsync(path, ct) : null;
    }

    private async Task<byte[]?> DownloadAsync(string url, CancellationToken ct)
    {
        await _downloads.WaitAsync(ct);
        try
        {
            using var resp = await http.GetAsync(url, ct);
            if (!resp.IsSuccessStatusCode) return null;
            var bytes = await resp.Content.ReadAsByteArrayAsync(ct);
            Directory.CreateDirectory(cacheDir);
            var path = DiskPath(url);
            var tmp = path + ".tmp";
            await File.WriteAllBytesAsync(tmp, bytes, ct);
            File.Move(tmp, path, overwrite: true);
            return bytes;
        }
        catch (Exception e) when (e is HttpRequestException or IOException or TaskCanceledException)
        {
            return null; // sin red: placeholder
        }
        finally
        {
            _downloads.Release();
        }
    }
}
