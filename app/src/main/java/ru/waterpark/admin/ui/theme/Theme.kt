package ru.waterpark.admin.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val AquaDeep = Color(0xFF0B6E99)
val AquaLight = Color(0xFF7FD1F2)
val AquaContainer = Color(0xFFC9E9F8)
val Teal = Color(0xFF00897B)
val Sand = Color(0xFFF4A261)
val Background = Color(0xFFF5FAFD)
val SurfaceVariant = Color(0xFFE3EEF4)
val Outline = Color(0xFF9DB4C0)
val Success = Color(0xFF2E7D32)
val Warning = Color(0xFFED6C02)
val Danger = Color(0xFFC62828)
val Info = Color(0xFF1565C0)

private val LightColors = lightColorScheme(
    primary = AquaDeep,
    onPrimary = Color.White,
    primaryContainer = AquaContainer,
    onPrimaryContainer = Color(0xFF00263A),
    secondary = Teal,
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFB2DFDB),
    onSecondaryContainer = Color(0xFF00251F),
    tertiary = Sand,
    onTertiary = Color(0xFF3B1F00),
    background = Background,
    onBackground = Color(0xFF10232B),
    surface = Color.White,
    onSurface = Color(0xFF10232B),
    surfaceVariant = SurfaceVariant,
    onSurfaceVariant = Color(0xFF41525C),
    outline = Outline,
    error = Danger,
    onError = Color.White
)

private val DarkColors = darkColorScheme(
    primary = AquaLight,
    onPrimary = Color(0xFF00263A),
    primaryContainer = Color(0xFF004D6B),
    onPrimaryContainer = Color(0xFFC9E9F8),
    secondary = Color(0xFF80CBC4),
    onSecondary = Color(0xFF00251F),
    tertiary = Color(0xFFFFCC80),
    onTertiary = Color(0xFF3B1F00),
    background = Color(0xFF081418),
    onBackground = Color(0xFFE1ECF1),
    surface = Color(0xFF10222A),
    onSurface = Color(0xFFE1ECF1),
    surfaceVariant = Color(0xFF22343D),
    onSurfaceVariant = Color(0xFFB9C9D2),
    outline = Color(0xFF6B7F8A),
    error = Color(0xFFFFB4AB),
    onError = Color(0xFF690005)
)

@Composable
fun WaterparkTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        typography = WaterparkTypography,
        content = content
    )
}
