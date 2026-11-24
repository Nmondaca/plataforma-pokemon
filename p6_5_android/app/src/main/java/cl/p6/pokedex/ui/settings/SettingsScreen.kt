package cl.p6.pokedex.ui.settings

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.background
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import cl.p6.pokedex.data.ResilientSource
import cl.p6.pokedex.data.SourceMode
import cl.p6.pokedex.ui.components.SectionCard
import kotlinx.coroutines.launch

/** Modo de datos (offline / API en la red local), información del snapshot y atribución. */
@Composable
fun SettingsScreen(
    source: ResilientSource,
    mode: SourceMode,
    savedUrl: String,
    onSaveUrl: (String) -> Unit,
    onModeChanged: () -> Unit,
    modifier: Modifier = Modifier,
) {
    var url by remember { mutableStateOf(savedUrl) }
    var testing by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    Column(
        modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        SectionCard("Fuente de datos") {
            Row(verticalAlignment = Alignment.CenterVertically) {
                val color = when (mode) {
                    SourceMode.Online -> Color(0xFF10B981)
                    SourceMode.Offline -> Color(0xFFF59E0B)
                    SourceMode.Unavailable -> Color(0xFFEF4444)
                }
                Spacer(Modifier.size(10.dp).background(color, CircleShape))
                Spacer(Modifier.width(8.dp))
                Text(if (mode == SourceMode.Online) "En línea" else if (mode == SourceMode.Offline) "Sin conexión" else "Sin datos",
                    fontWeight = FontWeight.SemiBold)
            }
            Text(source.description, style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(top = 4.dp))
        }

        SectionCard("API en la red local (opcional)") {
            Text(
                "La app funciona sin conexión con los datos incluidos. Para usar la API del PC, el " +
                    "celular debe estar en la misma Wi-Fi: usa la IP del PC (p. ej. http://192.168.1.10:8000) " +
                    "y permite el puerto 8000 en el firewall de Windows.",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            OutlinedTextField(
                value = url, onValueChange = { url = it },
                label = { Text("URL de la API") }, placeholder = { Text("http://192.168.1.10:8000") },
                singleLine = true, shape = RoundedCornerShape(12.dp),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
                modifier = Modifier.fillMaxWidth().padding(vertical = 10.dp),
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = !testing && url.isNotBlank(), onClick = {
                    testing = true
                    scope.launch {
                        val result = source.connect(url)
                        onSaveUrl(url)
                        message = if (result == SourceMode.Online) "Conectado a la API." else "La API no respondió: se sigue usando el snapshot."
                        testing = false
                        onModeChanged()
                    }
                }) { Text(if (testing) "Probando…" else "Conectar") }
                OutlinedButton(onClick = {
                    url = ""
                    onSaveUrl("")
                    scope.launch {
                        source.connect(null)
                        message = "Usando solo los datos offline."
                        onModeChanged()
                    }
                }) { Text("Solo offline") }
            }
            message?.let { Text(it, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 8.dp)) }
        }

        SectionCard("Datos incluidos") {
            val meta = source.snapshotMeta
            if (meta.isEmpty()) {
                Text("Este APK no incluye snapshot offline.", color = MaterialTheme.colorScheme.onSurfaceVariant)
            } else {
                listOf(
                    "Exportado" to (meta["exported_at"]?.take(16)?.replace('T', ' ') ?: "?"),
                    "Versión PokéAPI" to (meta["pokeapi_ref"]?.take(12) ?: "?"),
                    "Idioma" to (meta["lang"] ?: "?"),
                ).forEach { (k, v) ->
                    Row(Modifier.padding(vertical = 2.dp)) {
                        Text(k, Modifier.width(140.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(v)
                    }
                }
            }
        }

        Text(
            "Datos de PokéAPI (pokeapi.co). Pokémon y sus nombres son marcas de Nintendo, Game Freak y " +
                "The Pokémon Company. Proyecto no comercial de aprendizaje (P6).",
            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}
