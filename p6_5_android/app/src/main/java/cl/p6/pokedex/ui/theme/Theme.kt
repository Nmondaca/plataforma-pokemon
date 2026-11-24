package cl.p6.pokedex.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val Red = Color(0xFFDC2626)
private val RedLight = Color(0xFFF87171)

private val Light = lightColorScheme(
    primary = Red, onPrimary = Color.White,
    secondaryContainer = Color(0xFFFDE2E2), onSecondaryContainer = Color(0xFF5B0F0F),
    background = Color(0xFFFAFAFA), surface = Color(0xFFFAFAFA),
    surfaceContainer = Color.White, surfaceContainerHigh = Color(0xFFF4F4F5),
    outlineVariant = Color(0xFFE4E4E7),
)

private val Dark = darkColorScheme(
    primary = RedLight, onPrimary = Color(0xFF3B0A0A),
    secondaryContainer = Color(0xFF4A1414), onSecondaryContainer = Color(0xFFFDE2E2),
    background = Color(0xFF09090B), surface = Color(0xFF09090B),
    surfaceContainer = Color(0xFF18181B), surfaceContainerHigh = Color(0xFF27272A),
    outlineVariant = Color(0xFF27272A),
)

/** Tema propio (no colores dinámicos del sistema) para que coincida con la web y el escritorio. */
@Composable
fun PokedexTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (isSystemInDarkTheme()) Dark else Light, content = content)
}

/** Misma paleta por tipo que la web (format.ts) y el escritorio (TypeBrushConverter.cs). */
object TypeColors {
    private val colors = mapOf(
        "normal" to (0xFF9A9A85 to 0xFFFFFFFF), "fighting" to (0xFFB5402F to 0xFFFFFFFF),
        "flying" to (0xFF7F8FD9 to 0xFFFFFFFF), "poison" to (0xFF8C4A9C to 0xFFFFFFFF),
        "ground" to (0xFFC9A54F to 0xFF2B2110), "rock" to (0xFFA8933F to 0xFFFFFFFF),
        "bug" to (0xFF8BA12B to 0xFFFFFFFF), "ghost" to (0xFF5D5199 to 0xFFFFFFFF),
        "steel" to (0xFF8E9CAD to 0xFFFFFFFF), "fire" to (0xFFE5662E to 0xFFFFFFFF),
        "water" to (0xFF3F88E0 to 0xFFFFFFFF), "grass" to (0xFF4EA64A to 0xFFFFFFFF),
        "electric" to (0xFFF2C12E to 0xFF2B2408), "psychic" to (0xFFE9557F to 0xFFFFFFFF),
        "ice" to (0xFF6CC4CF to 0xFF10302F), "dragon" to (0xFF5A4FD6 to 0xFFFFFFFF),
        "dark" to (0xFF5A4A40 to 0xFFFFFFFF), "fairy" to (0xFFDF8AC6 to 0xFF3A1631),
    )

    fun background(identifier: String) = Color(colors[identifier]?.first ?: 0xFF777777)
    fun foreground(identifier: String) = Color(colors[identifier]?.second ?: 0xFFFFFFFF)
}
