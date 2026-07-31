# Implementación de Ruta Única con Múltiples Capacidades

## Resumen de la Implementación

Se ha implementado una **ruta única generalizada** (`GET /api/v1/ofertas`) que maneja todas las consultas del agente de IA con filtrado RBAC automático.

---

## ✅ Cambios Realizados

### 1. Schema Extendido (`app/schemas/oferta.py`)

**OfertaQueryParams** ahora soporta:
- Filtros básicos: `etapa`, `estatus`
- Búsquedas por entidad:
  - `sucursal_nombre` (requiere nivel 1-4)
  - `cliente_nombre` (todos los niveles)
  - `distribuidor_nombre` (requiere nivel 1-4)
- Filtros de fecha: `fecha_desde`, `fecha_hasta`
- Filtros de monto: `monto_min`, `monto_max`
- Paginación: `limit`, `offset`

### 2. Ruta Universal (`app/api/v1/routes/ofertas.py`)

```python
GET /api/v1/ofertas
```

**Endpoints consolidado** que acepta todos los parámetros como query strings.

**Ejemplos:**
```
GET /api/v1/ofertas?etapa=seguimiento
GET /api/v1/ofertas?sucursal_nombre=Vento%20Morelia
GET /api/v1/ofertas?cliente_nombre=Juan%20Pérez
GET /api/v1/ofertas?fecha_desde=2024-01-01&monto_min=50000
GET /api/v1/ofertas?etapa=autorizada&sucursal_nombre=Vento&monto_min=30000
```

### 3. Servicio Extendido (`app/services/oferta_service.py`)

**Método `get_ofertas()` actualizado** con:
- 11 parámetros de filtrado
- Validación de permisos por filtro
- Filtros aplicados en orden lógico
- RBAC automático (Row-Level Security)

**Métodos privados agregados:**
- `_apply_sucursal_filter()` - Con validación de permisos nivel 1-4
- `_apply_cliente_filter()` - Búsqueda fuzzy en nombre completo
- `_apply_distribuidor_filter()` - Con validación de permisos nivel 1-4
- `_apply_date_filter()` - Rango de fechas con validación de formato
- `_apply_amount_filter()` - Rango de montos

### 4. Validación RBAC Mejorada (`app/core/rbac/rbac_filter.py`)

**`extract_rbac_filters()` ahora:**
1. ✅ Decodifica header base64
2. ✅ Extrae username
3. ✅ **RE-VALIDA desde BD** (CRÍTICO)
4. ✅ Calcula hierarchy_level REAL desde BD
5. ✅ Detecta intentos de manipulación (logs de seguridad)
6. ✅ Retorna contexto VALIDADO

**Seguridad:**
```python
# Si el header reclama nivel diferente al de BD:
logger.warning(
    f"SECURITY ALERT: Level mismatch for {username}. "
    f"Claimed: {claimed_level}, DB: {verified_level}. "
    f"Using DB value."
)
```

### 5. Modelo Corregido (`app/models/complementarios.py`)

**Relación bidireccional agregada:**
- `Sucursal.distribuidor` → `Distribuidor`
- `Distribuidor.sucursales` → `List[Sucursal]`

---

## Matriz de Permisos por Tipo de Filtro

| Filtro | Nivel 1-2 | Nivel 3-4 | Nivel 5-6 | Nivel 7-9 |
|--------|-----------|-----------|-----------|-----------|
| `etapa` | ✅ Todas | ✅ Regionales | ✅ Sucursal | ✅ Propias |
| `estatus` | ✅ Todas | ✅ Regionales | ✅ Sucursal | ✅ Propias |
| `sucursal_nombre` | ✅ Todas | ✅ Su región | ❌ Denegado | ❌ Denegado |
| `cliente_nombre` | ✅ Todas | ✅ Regionales | ✅ Sucursal | ✅ Propias |
| `distribuidor_nombre` | ✅ Todos | ✅ El suyo | ❌ Denegado | ❌ Denegado |
| `fecha_desde/hasta` | ✅ Todas | ✅ Regionales | ✅ Sucursal | ✅ Propias |
| `monto_min/max` | ✅ Todas | ✅ Regionales | ✅ Sucursal | ✅ Propias |

---

## Ejemplos de Uso desde el Agente

### Tool del Agente (Python)

```python
async def query_ofertas(
    session_state: dict,
    etapa: str = None,
    sucursal_nombre: str = None,
    cliente_nombre: str = None,
    fecha_desde: str = None,
    fecha_hasta: str = None,
    monto_min: float = None,
    limit: int = 50
) -> dict:
    """Universal tool para consultar ofertas."""

    # Construir header RBAC (base64 JSON)
    rbac_context = {
        'username': session_state['user:username'],
        'hierarchy_level': session_state['user:hierarchy_level'],
        'data_scope': session_state['user:data_scope'],
    }

    rbac_filters_b64 = base64.b64encode(
        json.dumps(rbac_context).encode()
    ).decode()

    # Construir params dinámicamente
    params = {'limit': limit}
    if etapa:
        params['etapa'] = etapa
    if sucursal_nombre:
        params['sucursal_nombre'] = sucursal_nombre
    if cliente_nombre:
        params['cliente_nombre'] = cliente_nombre
    if fecha_desde:
        params['fecha_desde'] = fecha_desde
    if fecha_hasta:
        params['fecha_hasta'] = fecha_hasta
    if monto_min:
        params['monto_min'] = monto_min

    # Una sola llamada a una sola ruta
    response = await httpx.get(
        f"{settings.apification_url}/api/v1/ofertas",
        headers={'X-RBAC-Filters': rbac_filters_b64},
        params=params
    )

    return response.json()
```

### Casos de Uso

#### 1. Ofertas por Etapa
```python
# Usuario: "¿Cuántas ofertas tengo en seguimiento?"
result = await query_ofertas(session_state, etapa="seguimiento")
# GET /api/v1/ofertas?etapa=seguimiento
```

#### 2. Ofertas de Sucursal (Solo Nivel 1-4)
```python
# Usuario: "Dame las ofertas de la sucursal Vento Morelia"
result = await query_ofertas(session_state, sucursal_nombre="Vento Morelia")
# GET /api/v1/ofertas?sucursal_nombre=Vento%20Morelia
```

**Respuesta si nivel < 5:**
```json
{
  "status": "success",
  "count": 12,
  "data": [...],
  "filters_applied": {
    "username": "director.regional",
    "hierarchy_level": 3,
    "filter_type": "regional"
  }
}
```

**Respuesta si nivel >= 5:**
```json
{
  "detail": "Access denied: Only directors and regional managers can filter by sucursal"
}
```

#### 3. Ofertas de Cliente
```python
# Usuario: "Busca ofertas de Juan Pérez"
result = await query_ofertas(session_state, cliente_nombre="Juan Pérez")
# GET /api/v1/ofertas?cliente_nombre=Juan%20P%C3%A9rez
```

#### 4. Ofertas por Fecha y Monto
```python
# Usuario: "Ofertas de más de 50 mil pesos este mes"
result = await query_ofertas(
    session_state,
    fecha_desde="2024-02-01",
    fecha_hasta="2024-02-29",
    monto_min=50000
)
# GET /api/v1/ofertas?fecha_desde=2024-02-01&fecha_hasta=2024-02-29&monto_min=50000
```

#### 5. Consulta Combinada
```python
# Usuario: "Ofertas autorizadas de la sucursal Vento con más de 30 mil"
result = await query_ofertas(
    session_state,
    etapa="autorizada",
    sucursal_nombre="Vento Morelia",
    monto_min=30000
)
# GET /api/v1/ofertas?etapa=autorizada&sucursal_nombre=Vento%20Morelia&monto_min=30000
```

---

## Flujo de Ejecución

```
1. Agente recibe pregunta del usuario
   ↓
2. Agente identifica intención y parámetros
   ↓
3. Agente construye header X-RBAC-Filters (base64)
   {
     "username": "juan.perez",
     "hierarchy_level": 8,  // Este puede ser incorrecto
     "data_scope": "personal_clients"
   }
   ↓
4. Agente llama GET /api/v1/ofertas con query params
   ↓
5. API: extract_rbac_filters()
   - Decodifica header
   - Consulta BD para validar usuario
   - RE-CALCULA hierarchy_level desde BD (SEGURIDAD)
   - Retorna contexto VALIDADO
   ↓
6. API: get_ofertas()
   - Aplica filtros básicos (etapa, estatus)
   - Aplica filtros avanzados (sucursal, cliente, etc.)
     * Valida permisos por filtro
     * Lanza HTTPException 403 si sin permiso
   - Aplica filtros de fecha/monto
   - Aplica RBAC automático (Row-Level Security)
   - Ejecuta query
   ↓
7. API retorna resultados filtrados
   ↓
8. Agente formatea respuesta para usuario
```

---

## Seguridad Implementada

### ✅ Validación de Header
- Re-validación contra BD en cada request
- Hierarchy level siempre desde BD (nunca del header)
- Logs de intentos de manipulación

### ✅ Permisos por Filtro
- Sucursal: Solo nivel 1-4, validación de región
- Distribuidor: Solo nivel 1-4, validación de asignación
- Cliente: Todos los niveles (RBAC automático se encarga)

### ✅ RBAC Automático
- Siempre aplicado después de filtros
- No puede ser bypasseado
- Filtra según jerarquía real del usuario

### ✅ Validación de Entrada
- Formato de fechas validado
- Montos >= 0
- Límites de paginación (1-1000)

---

## Respuestas de Error

### 401 Unauthorized
```json
{
  "detail": "Missing RBAC filters. Please ensure you're authenticated."
}
```

### 403 Forbidden
```json
{
  "detail": "Access denied: Only directors and regional managers can filter by sucursal"
}
```

### 404 Not Found
```json
{
  "detail": "Sucursal 'Nombre Inexistente' not found"
}
```

### 400 Bad Request
```json
{
  "detail": "Invalid fecha_desde format: 2024/01/01. Use YYYY-MM-DD"
}
```

---

## Próximos Pasos

### Para Autenticación Google Cloud (Futuro)
1. Agregar validación de Google ID token
2. Extraer username del token verificado
3. Mantener re-validación BD como capa adicional
4. Configurar IAM en Cloud Run

### Para Vertex AI Agent
1. Crear OpenAPI spec con todos los query params
2. Configurar Extension con OIDC auth
3. Pasar contexto en Extension runtime config
4. Registrar tool en agente

---

## Documentación Generada

La ruta ahora está completamente documentada en OpenAPI con:
- Descripción detallada de cada query param
- Ejemplos de uso
- Códigos de respuesta (200, 403, 404)
- Requerimientos de RBAC por filtro

Puedes ver la doc en: `http://localhost:8000/docs`

---

## Testing

### Test Manual con cURL

```bash
# 1. Crear header RBAC (base64)
RBAC_HEADER=$(echo -n '{"username":"test_user","hierarchy_level":3}' | base64)

# 2. Test básico
curl "http://localhost:8000/api/v1/ofertas?etapa=seguimiento&limit=10" \
  -H "X-RBAC-Filters: $RBAC_HEADER"

# 3. Test búsqueda por sucursal
curl "http://localhost:8000/api/v1/ofertas?sucursal_nombre=Vento%20Morelia" \
  -H "X-RBAC-Filters: $RBAC_HEADER"

# 4. Test filtro combinado
curl "http://localhost:8000/api/v1/ofertas?etapa=autorizada&monto_min=50000&fecha_desde=2024-01-01" \
  -H "X-RBAC-Filters: $RBAC_HEADER"
```

### Test de Seguridad

```bash
# Intentar manipular hierarchy_level (debe usar el de BD)
FAKE_HEADER=$(echo -n '{"username":"promotor","hierarchy_level":1}' | base64)

curl "http://localhost:8000/api/v1/ofertas?sucursal_nombre=Test" \
  -H "X-RBAC-Filters: $FAKE_HEADER"

# Debe retornar 403 (el nivel real es 8, no 1)
# Y debe logear: "SECURITY ALERT: Level mismatch..."
```

---

## Resumen

✅ **Una sola ruta**: `GET /api/v1/ofertas`
✅ **Un solo header**: `X-RBAC-Filters`
✅ **Múltiples capacidades**: 10+ query params
✅ **RBAC automático**: Siempre aplicado
✅ **Seguridad**: Re-validación BD + logs
✅ **Flexible**: Combinación de filtros
✅ **Simple para agente**: Un solo tool

El agente puede hacer cualquier consulta usando la misma ruta y el mismo tool, con RBAC aplicado transparentemente según el nivel real del usuario en la base de datos.
