# Google Cloud Secret Manager - Guía de Uso

Esta guía explica cómo usar Google Cloud Secret Manager para gestionar credenciales de la base de datos.

## ⚠️ IMPORTANTE: Secretos SIEMPRE desde Secret Manager

**Las credenciales de la base de datos se obtienen EXCLUSIVAMENTE de Google Cloud Secret Manager.**

- ❌ **NO** se leen de `.env` (ni en local ni en producción)
- ✅ **SÍ** se obtienen siempre de Secret Manager API
- ✅ Comportamiento **idéntico** en local y producción
- ✅ Solo `GOOGLE_CLOUD_PROJECT` va en `.env`

## 📋 Tabla de Contenidos

1. [Arquitectura](#arquitectura)
2. [Desarrollo Local](#desarrollo-local)
3. [Configuración en Producción](#configuración-en-producción)
4. [Testing Local con Secret Manager](#testing-local-con-secret-manager)
5. [Troubleshooting](#troubleshooting)

---

## 🏗️ Arquitectura

### Estructura de Archivos

```
app/
├── core/
│   ├── config.py          # Configuración pública (host, port, database name)
│   ├── secrets.py         # 🆕 Gestión de secretos (user, password)
│   └── database.py        # Construcción de db_url usando secrets.py
```

### Separación de Responsabilidades

| Archivo | Responsabilidad | Ejemplos |
|---------|----------------|----------|
| `config.py` | Configuración **pública** y no sensible | `mysql_host`, `mysql_port`, `mysql_database` |
| `secrets.py` | Gestión de **secretos** | `MYSQL_USER`, `MYSQL_PASSWORD` |
| `database.py` | Construcción de conexión DB | Combina config + secrets → `db_url` |

### Flujo de Carga de Secretos

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Detectar Entorno                                          │
│    ENVIRONMENT=local/development → usar .env                 │
│    ENVIRONMENT=production + K_SERVICE → usar Secret Manager  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. Cargar Secretos (secrets.py)                             │
│    - Prioridad 1: Environment variables (.env)              │
│    - Prioridad 2: Cache (1 hora TTL)                        │
│    - Prioridad 3: Secret Manager API                        │
│    - Prioridad 4: Default values                            │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. Construir db_url (database.py)                           │
│    mysql+aiomysql://USER:PASS@HOST:PORT/DB                  │
└─────────────────────────────────────────────────────────────┘
```

---

## 💻 Desarrollo Local

### Paso 1: Autenticarse con gcloud

```bash
# Autenticarse (abre el navegador)
gcloud auth application-default login

# Configurar proyecto
gcloud config set project agent-platform-dev

# Verificar autenticación
gcloud auth application-default print-access-token
```

### Paso 2: Crear Secretos en Secret Manager

```bash
# Crear MYSQL_USER
echo -n "apification_user" | gcloud secrets create MYSQL_USER \
    --data-file=- \
    --replication-policy="automatic"

# Crear MYSQL_PASSWORD
echo -n "tu-password-seguro" | gcloud secrets create MYSQL_PASSWORD \
    --data-file=- \
    --replication-policy="automatic"

# Verificar que se crearon
gcloud secrets list
```

### Paso 3: Otorgar Permisos a TU USUARIO

```bash
# Obtener tu email
gcloud auth list

# Otorgar acceso a MYSQL_USER
gcloud secrets add-iam-policy-binding MYSQL_USER \
    --member="user:TU-EMAIL@gmail.com" \
    --role="roles/secretmanager.secretAccessor"

# Otorgar acceso a MYSQL_PASSWORD
gcloud secrets add-iam-policy-binding MYSQL_PASSWORD \
    --member="user:TU-EMAIL@gmail.com" \
    --role="roles/secretmanager.secretAccessor"

# Verificar permisos
gcloud secrets get-iam-policy MYSQL_USER
```

### Paso 4: Configurar `.env`

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar .env - SOLO agregar project ID
nano .env
```

**Contenido de `.env` (SOLO esto):**
```bash
# REQUIRED - Para acceder a Secret Manager
GOOGLE_CLOUD_PROJECT=agent-platform-dev

# Configuración no sensible (opcional)
# MYSQL_HOST=localhost
# MYSQL_PORT=3306
```

**⚠️ NO agregar `MYSQL_USER` ni `MYSQL_PASSWORD` al `.env`**

### Paso 5: Instalar Dependencias

```bash
# Instalar con pip
pip install -e ".[dev]"

# O con uv (más rápido)
uv pip install -e ".[dev]"
```

### Paso 6: Verificar Funcionamiento

```bash
# Ejecutar la aplicación
uvicorn app.main:app --reload

# Logs esperados:
# 🔐 Secret Manager initialized for project: agent-platform-dev
# 🔑 Secret 'MYSQL_USER' retrieved from Secret Manager
# 🔑 Secret 'MYSQL_PASSWORD' retrieved from Secret Manager
# 📊 Database URL constructed: mysql+aiomysql://apification_user:***@localhost:3306/apification
# ✅ Database connection verified (READ-ONLY mode)
```

**✅ Si ves estos logs, todo funciona correctamente!**

---

## ☁️ Configuración en Producción

**Nota**: Si ya creaste los secretos en desarrollo local (Paso 2), puedes saltarte el Paso 1.

### Paso 1: Crear Secretos (si no existen)

```bash
# Autenticarse con gcloud
gcloud auth login
gcloud config set project agent-platform-dev

# Verificar si ya existen
gcloud secrets list

# Si NO existen, crearlos:
echo -n "apification_user" | gcloud secrets create MYSQL_USER --data-file=-
echo -n "tu-password-seguro" | gcloud secrets create MYSQL_PASSWORD --data-file=-
```

### Paso 2: Otorgar Permisos al Service Account

```bash
# Obtener el service account de Cloud Run
# Opción A: Ver en la consola de Cloud Run
# Opción B: Listar service accounts
gcloud iam service-accounts list

# Otorgar acceso a MYSQL_PASSWORD
gcloud secrets add-iam-policy-binding MYSQL_PASSWORD \
    --member="serviceAccount:YOUR-SERVICE-ACCOUNT@agent-platform-dev.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

# Otorgar acceso a MYSQL_USER
gcloud secrets add-iam-policy-binding MYSQL_USER \
    --member="serviceAccount:YOUR-SERVICE-ACCOUNT@agent-platform-dev.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

# Verificar permisos
gcloud secrets get-iam-policy MYSQL_PASSWORD
```

### Paso 3: Configurar Variables de Entorno en Cloud Run

En tu workflow de GitHub Actions (`.github/workflows/shared-deploy-cloudrun.yaml`), agregar:

```yaml
- name: Deploy to Cloud Run
  run: |
    gcloud run deploy ${{ secrets.service-name }} \
      --image ${{ steps.build-uri.outputs.image-uri }} \
      --region ${{ secrets.region }} \
      --platform managed \
      --set-env-vars="ENVIRONMENT=production" \
      --set-env-vars="GOOGLE_CLOUD_PROJECT=agent-platform-dev"
```

### Paso 4: Verificar en Cloud Run

```bash
# Ver logs de Cloud Run
gcloud run services logs read YOUR-SERVICE-NAME --limit=50

# Logs esperados:
# 🔐 Secret Manager initialized for project: agent-platform-dev
# 🔑 Secret 'MYSQL_USER' retrieved from Secret Manager
# 🔑 Secret 'MYSQL_PASSWORD' retrieved from Secret Manager
# 📊 Database URL constructed: mysql+aiomysql://apification_user:***@HOST:PORT/DB
# ✅ Database connection verified (READ-ONLY mode)
```

---

## 🔧 Troubleshooting

### Error: `GOOGLE_CLOUD_PROJECT or GCP_PROJECT_ID environment variable required`

**Causa**: Falta configurar el project ID en `.env`

**Solución**:
```bash
# Agregar a .env
echo "GOOGLE_CLOUD_PROJECT=agent-platform-dev" >> .env
```

---

### Error: `Permission denied accessing secret 'MYSQL_PASSWORD'`

**Causa**: El service account no tiene permisos para acceder al secret

**Solución**:
```bash
# Otorgar permisos
gcloud secrets add-iam-policy-binding MYSQL_PASSWORD \
    --member="serviceAccount:YOUR-SA@PROJECT.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
```

---

### Error: `Secret 'MYSQL_PASSWORD' not found in Secret Manager`

**Causa**: El secret no existe en Secret Manager

**Solución**:
```bash
# Crear el secret
echo -n "tu-password" | gcloud secrets create MYSQL_PASSWORD --data-file=-
```

---

### Error: `google-cloud-secret-manager not installed`

**Causa**: Falta la dependencia

**Solución**:
```bash
pip install google-cloud-secret-manager
# O reinstalar todo
pip install -e ".[dev]"
```

---

### Warning: `No project ID found for Secret Manager`

**Causa**: Falta `GOOGLE_CLOUD_PROJECT` en las variables de entorno

**Solución**:
```bash
# Opción 1: Agregar a .env
GOOGLE_CLOUD_PROJECT=agent-platform-dev

# Opción 2: Agregar a Cloud Run deployment
--set-env-vars="GOOGLE_CLOUD_PROJECT=agent-platform-dev"
```

---

### Los secretos están cacheados por 1 hora

**Comportamiento esperado**: Para reducir llamadas a la API, los secretos se cachean por 1 hora

**Limpiar cache manualmente** (solo para testing):
```python
from app.core.secrets import get_secret_manager

secret_manager = get_secret_manager()
secret_manager.clear_cache()
```

---

## 📚 Recursos Adicionales

- [Google Cloud Secret Manager Docs](https://cloud.google.com/secret-manager/docs)
- [FastAPI Settings Management](https://fastapi.tiangolo.com/advanced/settings/)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [ADC (Application Default Credentials)](https://cloud.google.com/docs/authentication/application-default-credentials)

---

## 🔑 Resumen de Comandos Útiles

```bash
# Crear secret
echo -n "value" | gcloud secrets create SECRET_NAME --data-file=-

# Actualizar secret
echo -n "new-value" | gcloud secrets versions add SECRET_NAME --data-file=-

# Ver valor de un secret (requiere permisos)
gcloud secrets versions access latest --secret="SECRET_NAME"

# Listar secrets
gcloud secrets list

# Ver permisos de un secret
gcloud secrets get-iam-policy SECRET_NAME

# Otorgar acceso
gcloud secrets add-iam-policy-binding SECRET_NAME \
    --member="serviceAccount:SA@PROJECT.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

# Revocar acceso
gcloud secrets remove-iam-policy-binding SECRET_NAME \
    --member="serviceAccount:SA@PROJECT.iam.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
```

---

## ✅ Checklist de Implementación

### Desarrollo Local
- [ ] Copiar `.env.example` → `.env`
- [ ] Configurar `MYSQL_PASSWORD` en `.env`
- [ ] Instalar dependencias: `pip install -e ".[dev]"`
- [ ] Verificar que la app inicia correctamente

### Producción (Cloud Run)
- [ ] Crear secrets en Secret Manager
- [ ] Otorgar permisos al service account de Cloud Run
- [ ] Configurar `ENVIRONMENT=production` en Cloud Run
- [ ] Configurar `GOOGLE_CLOUD_PROJECT` en Cloud Run
- [ ] Desplegar y verificar logs
- [ ] Confirmar conexión a base de datos

---

**Última actualización**: 2026-01-06
