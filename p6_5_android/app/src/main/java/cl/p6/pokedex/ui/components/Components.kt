package cl.p6.pokedex.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import cl.p6.pokedex.data.Ref
import cl.p6.pokedex.ui.theme.TypeColors
import coil3.compose.SubcomposeAsyncImage

/** Insignia de tipo con la paleta compartida por las tres Pokédex. */
@Composable
fun TypeBadge(type: Ref, modifier: Modifier = Modifier, small: Boolean = true) {
    Text(
        text = type.name,
        color = TypeColors.foreground(type.identifier),
        fontSize = if (small) 11.sp else 13.sp,
        fontWeight = FontWeight.SemiBold,
        modifier = modifier
            .clip(RoundedCornerShape(50))
            .background(TypeColors.background(type.identifier))
            .padding(horizontal = if (small) 8.dp else 12.dp, vertical = 2.dp),
    )
}

/**
 * Artwork oficial desde PokeAPI/sprites (Coil cachea en memoria y disco: offline se ven las
 * imágenes ya vistas). Si no hay imagen o no hay red, placeholder propio.
 */
@Composable
fun PokemonImage(url: String, contentDescription: String, size: Dp, modifier: Modifier = Modifier) {
    SubcomposeAsyncImage(
        model = url,
        contentDescription = contentDescription,
        modifier = modifier.size(size),
        error = { Placeholder(size) },
        loading = { Box(Modifier.fillMaxSize()) },
    )
}

@Composable
private fun Placeholder(size: Dp) {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Box(
            Modifier
                .size(size * 0.7f)
                .clip(CircleShape)
                .background(MaterialTheme.colorScheme.surfaceContainerHigh),
            contentAlignment = Alignment.Center,
        ) {
            Text("?", fontSize = (size.value * 0.3f).sp, fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

/** Tarjeta con título (secciones de la ficha). */
@Composable
fun SectionCard(title: String, modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
    ) {
        Column(Modifier.padding(16.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold,
                modifier = Modifier.padding(bottom = 12.dp))
            content()
        }
    }
}
