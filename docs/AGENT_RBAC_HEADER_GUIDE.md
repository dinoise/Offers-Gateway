# Guía: Cómo Construir el Header X-RBAC-Filters

## Problema Común

❌ **INCORRECTO**: Enviar todo el response de `/api/v1/rbac/context/{username}`

```json
{
    "status": "success",
    "data": {
        "username": "ROGELIO.MAN",
        "user_pk": 4058,
        ...
    }
}
```

✅ **CORRECTO**: Enviar solo el campo `data`

```json
{
    "username": "ROGELIO.MAN",
    "user_pk": 4058,
    "role_id": 10,
    "hierarchy_level": 8,
    ...
}
```

---

## Solución Implementada

La API ahora **detecta automáticamente** si se envió el response completo y extrae el campo `data`.

**Logs cuando esto ocurre:**
```
WARNING: Received full response object in X-RBAC-Filters.
         Extracting 'data' field. Please send only the data object.
```

Esto significa que la API funciona con ambos formatos, pero es mejor enviar solo `data`.

---

## Cómo Construir el Header Correctamente

### Opción 1: Extraer solo `data` (RECOMENDADO)

```python
# En tu agente (mk-agent-commercial)
async def create_rbac_header(username: str) -> str:
    """Create X-RBAC-Filters header from RBAC context endpoint."""

    # Paso 1: Obtener contexto RBAC
    response = await httpx.get(
        f"{settings.apification_url}/api/v1/rbac/context/{username}"
    )
    response_data = response.json()

    # Paso 2: Extraer SOLO el campo 'data'
    rbac_context = response_data['data']  # ← IMPORTANTE

    # Paso 3: Codificar a base64 (UTF-8)
    json_str = json.dumps(rbac_context, ensure_ascii=False)  # ← ensure_ascii=False para acentos
    base64_bytes = base64.b64encode(json_str.encode('utf-8'))
    base64_str = base64_bytes.decode('utf-8')

    return base64_str
```

### Opción 2: Usar diccionario manual (Alternativa)

```python
async def create_rbac_header_manual(username: str) -> str:
    """Create X-RBAC-Filters header manually (minimal version)."""

    # Solo necesitas el username, el resto se valida desde BD
    rbac_context = {
        'username': username
    }

    # Codificar a base64 (UTF-8)
    json_str = json.dumps(rbac_context, ensure_ascii=False)
    base64_bytes = base64.b64encode(json_str.encode('utf-8'))
    base64_str = base64_bytes.decode('utf-8')

    return base64_str
```

---

## Encoding de Caracteres Especiales

### Problema con Acentos

El error que viste:
```
'utf-8' codec can't decode byte 0xed in position 350
```

Ocurre cuando hay acentos mal codificados (como en "Asesoría").

### Solución

Usar `ensure_ascii=False` al serializar JSON:

```python
# ❌ INCORRECTO (puede causar problemas con acentos)
json_str = json.dumps(data)

# ✅ CORRECTO (maneja acentos correctamente)
json_str = json.dumps(data, ensure_ascii=False)
```

---

## Ejemplo Completo: Tool del Agente

```python
import json
import base64
import httpx
from typing import Optional

async def query_ofertas_with_rbac(
    username: str,
    etapa: Optional[str] = None,
    sucursal_nombre: Optional[str] = None,
    limite: int = 50
) -> dict:
    """
    Query ofertas con RBAC automático.

    Args:
        username: Username del usuario actual
        etapa: Filtro por etapa (opcional)
        sucursal_nombre: Filtro por sucursal (opcional)
        limite: Límite de resultados

    Returns:
        Dict con ofertas filtradas según RBAC
    """
    # Paso 1: Crear header RBAC
    # La API re-valida desde BD, así que solo necesitas username
    rbac_context = {'username': username}

    # Codificar a base64 (UTF-8 para acentos)
    json_str = json.dumps(rbac_context, ensure_ascii=False)
    rbac_header = base64.b64encode(json_str.encode('utf-8')).decode('utf-8')

    # Paso 2: Construir query params
    params = {'limit': limite}
    if etapa:
        params['etapa'] = etapa
    if sucursal_nombre:
        params['sucursal_nombre'] = sucursal_nombre

    # Paso 3: Llamar API
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{settings.apification_url}/api/v1/ofertas",
            headers={'X-RBAC-Filters': rbac_header},
            params=params
        )

    # Paso 4: Manejar errores
    if response.status_code == 403:
        return {
            "error": "No tienes permiso para acceder a este recurso",
            "detail": response.json().get('detail')
        }
    elif response.status_code == 404:
        return {
            "error": "Recurso no encontrado",
            "detail": response.json().get('detail')
        }

    return response.json()
```

---

## Validación desde la API

La API **siempre re-valida** el contexto desde la base de datos:

```python
# Lo que envías en el header:
{
    "username": "ROGELIO.MAN",
    "hierarchy_level": 1  # ← Puedes poner cualquier cosa
}

# Lo que la API usa realmente:
{
    "username": "ROGELIO.MAN",
    "hierarchy_level": 8,  # ← Consultado desde BD (tabla usuario.fk_rol)
    "user_pk": 4058,       # ← Desde BD
    "sucursal_id": 190,    # ← Desde BD
    "distribuidor_id": 14  # ← Desde BD
}
```

**Esto significa**:
- No puedes manipular tu nivel jerárquico
- No puedes acceder a datos de otra sucursal
- La API siempre usa los valores reales de la BD

---

## Resumen

### ✅ Lo que DEBES hacer:

1. Enviar solo el campo `data` del response de RBAC context
2. Usar `ensure_ascii=False` al serializar JSON
3. Codificar a UTF-8 antes de base64
4. Decodificar de UTF-8 después de base64

### ❌ Lo que NO debes hacer:

1. Enviar el response completo (con "status" y "data")
2. Confiar en que el `hierarchy_level` del header se usará (siempre se valida desde BD)
3. Usar encoding diferente a UTF-8

### 🔒 Seguridad:

- La API **SIEMPRE** re-valida desde BD
- No es posible manipular permisos vía header
- Logs de seguridad detectan intentos de manipulación

---

## Testing

### Test 1: Header Correcto

```bash
# Crear header con solo data
echo -n '{"username":"test_user"}' | base64

# Usar el header
curl "http://localhost:8000/api/v1/ofertas?etapa=seguimiento" \
  -H "X-RBAC-Filters: eyJ1c2VybmFtZSI6InRlc3RfdXNlciJ9"
```

### Test 2: Header con Response Completo (funciona pero con warning)

```bash
# Crear header con response completo
echo -n '{"status":"success","data":{"username":"test_user"}}' | base64

# La API extraerá 'data' automáticamente y logueará warning
curl "http://localhost:8000/api/v1/ofertas?etapa=seguimiento" \
  -H "X-RBAC-Filters: eyJzdGF0dXMiOiJzdWNjZXNzIiwiZGF0YSI6eyJ1c2VybmFtZSI6InRlc3RfdXNlciJ9fQ=="
```

### Test 3: Con Acentos

```bash
# Crear header con acentos
python3 << 'EOF'
import json
import base64

data = {
    "username": "ROGELIO.MAN",
    "nivel_asignado": {
        "nombre_entidad": "QA-Asesoría 2"  # Con acento
    }
}

# ensure_ascii=False es crítico
json_str = json.dumps(data, ensure_ascii=False)
b64 = base64.b64encode(json_str.encode('utf-8')).decode('utf-8')
print(b64)
EOF

# Usar el resultado en curl
```

---

## Troubleshooting

### Error: "Invalid continuation byte"

**Causa**: Acentos mal codificados
**Solución**: Usar `ensure_ascii=False` y encoding UTF-8

### Error: "Missing required field: username"

**Causa**: Enviaste el response completo sin extraer 'data'
**Solución**: La API ahora lo maneja automáticamente, pero verifica los logs

### Error: "Usuario not found"

**Causa**: Username incorrecto o no existe en BD
**Solución**: Verifica que el username esté correcto

### Warning en logs: "Level mismatch"

**Causa**: El `hierarchy_level` del header no coincide con BD
**Solución**: Normal, la API usa el de BD. No es un error.
