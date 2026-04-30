# Snake Nokia

Un juego de Snake clásico para Android con la estética auténtica del Nokia 3310.

## Características

- 🎮 Jugabilidad idéntica al Nokia 3310 original
- 🎨 Pantalla LCD auténtica con colores verdes y negros
- 📈 Niveles progresivos con velocidad incrementada
- 🎯 Controles táctiles: swipe + D-pad en pantalla
- 📱 Totalmente funcional en Android

## Controles

- **Swipe**: Desliza hacia arriba/abajo/izquierda/derecha en el tablero para controlar la serpiente
- **D-pad**: Usa los botones direccionales en pantalla
- **Pausa**: Presiona el botón del centro (pausa)

## Instalación y Ejecución

### Requisitos
- Flutter SDK instalado ([obtener Flutter](https://flutter.dev/docs/get-started/install))
- Android Studio con Android SDK (para emulador o dispositivo)

### Pasos para ejecutar

1. Navega a la carpeta del proyecto:
```bash
cd snake_nokia
```

2. Instala las dependencias:
```bash
flutter pub get
```

3. Ejecuta en emulador o dispositivo:
```bash
flutter run
```

### Compilar APK de release

Para generar un APK compilado para release:

```bash
flutter build apk --release
```

El APK estará en: `build/app/outputs/flutter-apk/app-release.apk`

## Estructura del Proyecto

```
snake_nokia/
├── lib/
│   ├── main.dart              # Punto de entrada
│   ├── snake_game.dart        # Lógica del juego
│   ├── game_page.dart         # UI principal
│   └── widgets/
│       ├── game_board.dart    # Canvas del tablero
│       ├── direction_pad.dart  # D-pad de controles
│       └── nokia_frame.dart    # Marco decorativo
├── android/                   # Configuración Android
├── pubspec.yaml              # Dependencias Flutter
└── README.md
```

## Jugabilidad

- La serpiente se mueve continuamente
- Come comida (■) para crecer
- Evita chocar con las paredes (bordes) o contigo mismo
- Cada comida suma +10 puntos
- El nivel aumenta cada 50 puntos, haciendo el juego más rápido
- El juego termina cuando chocas

¡Que disfrutes el juego! 🐍
