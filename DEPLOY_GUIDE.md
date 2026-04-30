# FluentFast — Guía Completa de Deploy

## 🎯 Resumen
Vamos a desplegar FluentFast en **Railway** (backend) + **Supabase** (base de datos) en ~30 minutos.

**Costo**: Completamente gratis (tier gratuito)

---

## 📋 Requisitos Previos

- [ ] Cuenta GitHub (para conectar Railway)
- [ ] Cuenta en Railway (https://railway.app)
- [ ] Cuenta en Supabase (https://supabase.com)
- [ ] ANTHROPIC_API_KEY (tu API key de Claude)

---

## 🗄️ Paso 1: Crear Base de Datos en Supabase (5 min)

### 1.1 Crear proyecto
1. Ir a https://supabase.com
2. Hacer click en "New Project"
3. **Project name**: `fluentfast`
4. **Database password**: Guardar en lugar seguro
5. **Region**: Elegir la más cercana a ti
6. Click "Create new project" (espera 1-2 min)

### 1.2 Copiar conexión
1. Click en "Settings" → "Database"
2. Buscar "Connection string"
3. Copiar la URL tipo:
   ```
   postgresql://postgres:PASSWORD@aws-0-us-east-1.pooler.supabase.com:5432/postgres
   ```
4. **Reemplazar `PASSWORD` con tu contraseña**
5. Guardar como variable `DATABASE_URL`

### 1.3 Crear tablas
1. En Supabase, ir a "SQL Editor"
2. Click en "New query"
3. Copiar y ejecutar este SQL:

```sql
-- Crear tablas (ya están en models.py, pero ejecutar aquí para asegurar)
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR UNIQUE,
    name VARCHAR,
    cef_level VARCHAR DEFAULT 'A1',
    current_week INTEGER DEFAULT 1,
    streak_days INTEGER DEFAULT 0,
    total_xp INTEGER DEFAULT 0,
    last_session_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    fcm_token VARCHAR
);

CREATE TABLE IF NOT EXISTS sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    started_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    week_number INTEGER,
    session_type VARCHAR,
    xp_earned INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    words_spoken INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS messages (
    id SERIAL PRIMARY KEY,
    session_id INTEGER REFERENCES sessions(id),
    role VARCHAR,
    content TEXT,
    timestamp TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS vocabulary (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    word VARCHAR,
    definition VARCHAR,
    example_sentence VARCHAR,
    cef_level VARCHAR,
    category VARCHAR,
    first_seen_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS srs_cards (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    vocab_id INTEGER REFERENCES vocabulary(id),
    ease_factor FLOAT DEFAULT 2.5,
    interval_days INTEGER DEFAULT 1,
    repetitions INTEGER DEFAULT 0,
    last_reviewed_at TIMESTAMP,
    next_review_at TIMESTAMP DEFAULT NOW()
);
```

4. Click "Run" ✅

---

## 🚀 Paso 2: Deploy en Railway (10 min)

### 2.1 Preparar repositorio Git
```bash
cd "c:\Users\Juliàn\OneDrive\Escritorio\Claude"
git add -A
git commit -m "Prepare for Railway deploy: add Procfile and runtime.txt"
git push origin main
```

### 2.2 Conectar Railway
1. Ir a https://railway.app
2. Click "New Project" → "Deploy from GitHub repo"
3. Conectar tu cuenta GitHub
4. Seleccionar el repo `claude` (o tu repo donde está el código)
5. Railway detectará automáticamente que es Python + Flask
6. Click "Deploy"

### 2.3 Configurar variables de entorno
1. En Railway, ir a "Settings" → "Variables"
2. Agregar estas variables:

```
ANTHROPIC_API_KEY=sk-ant-... (tu API key)
DATABASE_URL=postgresql://postgres:PASSWORD@... (de Supabase)
FLASK_ENV=production
```

3. Click "Save"

### 2.4 Esperar deploy
- Railway compila el proyecto (~2 min)
- Si todo va bien, verás el URL de tu app: `https://fluentfast-prod-xxxxx.up.railway.app`
- Copy este URL (lo necesitarás en Flutter)

---

## 📱 Paso 3: Configurar Flutter App para Producción

### 3.1 Actualizar URL de backend
En `english_app/lib/main.dart`:

```dart
final apiServiceProvider = Provider((ref) {
  return ApiService(
    baseUrl: 'https://fluentfast-prod-xxxxx.up.railway.app',  // ← Aquí va tu URL de Railway
    apiKey: 'your-api-key',
  );
});
```

### 3.2 Actualizar AndroidManifest.xml
En `english_app/android/app/src/main/AndroidManifest.xml`:

Asegúrate de que tengas estos permisos:
```xml
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.RECORD_AUDIO" />
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
```

---

## 📦 Paso 4: Build APK Release (10 min)

```bash
cd "c:\Users\Juliàn\OneDrive\Escritorio\Claude\english_app"

# Descargar dependencias
flutter pub get

# Compilar APK release
flutter build apk --release

# ✅ Tu APK está en:
# build/app/outputs/flutter-app.release.apk
```

### Tamaño esperado: ~50-80 MB

---

## 🧪 Paso 5: Testing End-to-End (15 min)

### 5.1 Instalar APK en Android
```bash
# Conectar dispositivo Android por USB
# Habilitar "USB Debugging" en Configuración → Opciones de desarrollador

flutter install -v
```

### 5.2 Test flow completo

**Test 1: Signup + Placement**
- [ ] Abrir app
- [ ] Hacer click en "Comenzar gratis"
- [ ] Llenar nombre y email
- [ ] Pasar placement test (conversar con Claude)
- [ ] Detectar nivel (ej: A1+)

**Test 2: Home + Lesson**
- [ ] Ver home screen con streak + XP
- [ ] Hacer click "Comenzar lección"
- [ ] Pasar por las 5 fases
- [ ] Hablar con micrófono (voice input)
- [ ] Completar lección y ganar XP

**Test 3: Progress**
- [ ] Ver progreso en CEF level
- [ ] Ver gráficas de XP
- [ ] Ver streak counter

**Test 4: Achievements**
- [ ] Ver logros desbloqueados
- [ ] Ver logros lockeados

Si todo funciona ✅ → Listo para publicar

---

## 🎮 Paso 6: Publicar en Google Play Store (1-2 días)

### 6.1 Crear cuenta Developer
1. Ir a https://play.google.com/console
2. Crear cuenta (costo único: $25)
3. Completar perfil y información fiscal

### 6.2 Generar signing key
```bash
cd english_app/android

# Crear keystore (responder preguntas)
keytool -genkey -v -keystore release.keystore \
  -keyalg RSA -keysize 2048 -validity 10000 -alias fluentfast

# Crear key.properties
echo "storeFile=release.keystore" > key.properties
echo "storePassword=YOUR_PASSWORD" >> key.properties
echo "keyAlias=fluentfast" >> key.properties
echo "keyPassword=YOUR_PASSWORD" >> key.properties
```

### 6.3 Build signed APK
```bash
cd english_app
flutter build apk --release --obfuscate --split-debug-info=build/app/outputs/symbols
```

### 6.4 Subir a Play Store
1. En Google Play Console, crear "New app"
2. Llenar: nombre, descripción, screenshots, categoría, rating, privacidad
3. Subir APK firmado
4. Esperar review (1-2 días típicamente)

---

## ✅ Checklist Final

- [ ] Railway URL funcionando en navegador
- [ ] Base de datos Supabase con tablas creadas
- [ ] APK instalado y testeado en dispositivo
- [ ] Flow completo: signup → placement → lesson → progress
- [ ] Voz (STT + TTS) funcionando
- [ ] XP y streak tracking funcionando
- [ ] Google Play Store submission completada

---

## 🔧 Troubleshooting

### Error: "Connection refused" al conectar a base de datos
```
Solución: Verificar que DATABASE_URL sea correcto en Railway
- Ir a Railway → Settings → Variables
- Asegúrate que DATABASE_URL está completa con contraseña
```

### Error: "CORS" cuando llama API desde Flutter
```
Solución: Agregar CORS headers en app.py:

from flask_cors import CORS
CORS(app)
```

### Error: "Speech to text no funciona"
```
Solución: Verificar permisos en AndroidManifest.xml
- Incluir: <uses-permission android:name="android.permission.RECORD_AUDIO" />
```

### Error: "Anthropic API key inválida"
```
Solución: Verificar en Railway → Settings → Variables
- ANTHROPIC_API_KEY debe estar completa (comienza con "sk-ant-")
```

---

## 📞 URLs Importantes

| Servicio | URL |
|----------|-----|
| Railway | https://railway.app |
| Supabase | https://supabase.com |
| Google Play Console | https://play.google.com/console |
| Anthropic Dashboard | https://console.anthropic.com |

---

## 🎉 ¡Listo!

Cuando completar estos pasos, tendrás:
- ✅ Backend en producción (Railway)
- ✅ Base de datos en producción (Supabase)
- ✅ App Android funcionando (Google Play Store)
- ✅ Sistema de IA adaptativo completamente operacional
- ✅ Gamificación, progreso, logros funcionando

**Tiempo total**: ~1-2 horas para setup + 2-3 días para Play Store review

**Costo**: $0 (tiers gratuitos de todo)

---

**Nota**: Si tienes errores, verifica:
1. DATABASE_URL correcta en Railway
2. ANTHROPIC_API_KEY activa y con créditos
3. Permisos Android en AndroidManifest.xml
4. Flutter versión >= 3.19
