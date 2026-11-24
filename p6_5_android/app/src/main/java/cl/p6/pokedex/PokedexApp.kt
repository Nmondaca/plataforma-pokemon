package cl.p6.pokedex

import android.app.Application
import android.content.Context
import cl.p6.pokedex.data.ResilientSource
import cl.p6.pokedex.data.SnapshotSource
import java.io.File
import java.io.FileNotFoundException
import java.util.concurrent.TimeUnit
import okhttp3.OkHttpClient

/**
 * Raíz de composición (sin framework de DI: son pocas dependencias).
 * Al primer inicio, o tras actualizar la app, copia el snapshot del APK al almacenamiento interno
 * (SQLite necesita un archivo real para abrirlo).
 */
class PokedexApp : Application() {
    lateinit var source: ResilientSource
        private set

    val settings by lazy { getSharedPreferences("settings", Context.MODE_PRIVATE) }

    override fun onCreate() {
        super.onCreate()
        val http = OkHttpClient.Builder()
            .connectTimeout(5, TimeUnit.SECONDS)
            .readTimeout(15, TimeUnit.SECONDS)
            .build()
        source = ResilientSource(installSnapshot()?.let(::SnapshotSource), http)
    }

    var apiUrl: String
        get() = settings.getString(KEY_API_URL, "").orEmpty()
        set(value) = settings.edit().putString(KEY_API_URL, value.trim()).apply()

    private fun installSnapshot(): File? {
        val target = File(filesDir, SNAPSHOT)
        val installedAt = packageManager.getPackageInfo(packageName, 0).lastUpdateTime
        if (target.exists() && target.lastModified() >= installedAt) return target
        return try {
            val tmp = File(filesDir, "$SNAPSHOT.tmp")
            assets.open(SNAPSHOT).use { input -> tmp.outputStream().use { input.copyTo(it) } }
            tmp.renameTo(target)
            target
        } catch (e: FileNotFoundException) {
            null // APK compilado sin snapshot: solo modo en línea
        }
    }

    companion object {
        private const val SNAPSHOT = "pokedex_snapshot.sqlite"
        private const val KEY_API_URL = "api_url"
    }
}
