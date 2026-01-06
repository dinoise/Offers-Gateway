# Guía para Agente IA - API de Ofertas MaxiKash

**Propósito**: Este documento está diseñado para ser consumido por un agente basado en Gemini que interpreta peticiones de usuarios naturales y las convierte en llamadas API estructuradas.

**Versión API**: v1
**Base URL**: `https://YOUR-API-DOMAIN/api/v1`
**Método**: `GET`

---

## 📋 Definición de la Función para Gemini

```json
{
  "name": "buscar_ofertas",
  "description": "Busca ofertas de financiamiento en MaxiKash aplicando filtros dinámicos según la petición del usuario. Esta función respeta automáticamente los permisos RBAC del usuario (niveles 1-9). Usa esta función cuando el usuario pida ver, buscar, consultar o listar ofertas de crédito.",
  "parameters": {
    "type": "object",
    "properties": {
      "etapa": {
        "type": "string",
        "description": "Etapa del flujo de trabajo de la oferta. Valores posibles: 'Captura', 'Autorización', 'Entrega', 'Seguimiento'. Usa cuando el usuario mencione términos como 'en proceso', 'autorizadas', 'entregadas', 'en seguimiento'.",
        "enum": ["Captura", "Autorización", "Entrega", "Seguimiento"]
      },
      "estatus": {
        "type": "string",
        "description": "Estado actual de la oferta. Valores posibles: 'Activo', 'Cancelado', 'Rechazado'. Usa cuando el usuario mencione 'activas', 'canceladas', 'rechazadas'.",
        "enum": ["Activo", "Cancelado", "Rechazado"]
      },
      "sucursal_nombre": {
        "type": "string",
        "description": "Nombre de la sucursal (búsqueda difusa). Usa cuando el usuario mencione una sucursal específica o localización. Ejemplo: 'Vento Morelia', 'Chapultepec'. IMPORTANTE: Solo usuarios nivel 1-4 pueden usar este filtro.",
        "maxLength": 200
      },
      "cliente_nombre": {
        "type": "string",
        "description": "Nombre del cliente (búsqueda difusa, palabra por palabra). Usa cuando el usuario pida ver ofertas de un cliente específico. Acepta nombres parciales o completos. Ejemplo: 'Juan Pérez', 'María', 'BALDEMAR AGUILAR'. Disponible para TODOS los niveles.",
        "maxLength": 200
      },
      "distribuidor_nombre": {
        "type": "string",
        "description": "Nombre del distribuidor/proveedor. Usa cuando el usuario mencione un distribuidor o marca específica. Ejemplo: 'Italika', 'Vento'. IMPORTANTE: Solo usuarios nivel 1-4 pueden usar este filtro.",
        "maxLength": 200
      },
      "fecha_desde": {
        "type": "string",
        "format": "date",
        "description": "Fecha inicial del rango (formato: YYYY-MM-DD). Usa cuando el usuario pida ofertas 'desde', 'a partir de', 'después de' una fecha específica. Filtra por fecha de apertura de la oferta.",
        "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
      },
      "fecha_hasta": {
        "type": "string",
        "format": "date",
        "description": "Fecha final del rango (formato: YYYY-MM-DD). Usa cuando el usuario pida ofertas 'hasta', 'antes de', 'durante' un periodo. Filtra por fecha de apertura de la oferta.",
        "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
      },
      "monto_min": {
        "type": "number",
        "description": "Monto mínimo a financiar en pesos mexicanos. Usa cuando el usuario pida ofertas 'mayores a', 'más de', 'desde' cierto monto. Ejemplo: 50000 para $50,000 MXN.",
        "minimum": 0
      },
      "monto_max": {
        "type": "number",
        "description": "Monto máximo a financiar en pesos mexicanos. Usa cuando el usuario pida ofertas 'menores a', 'hasta', 'máximo' cierto monto. Ejemplo: 100000 para $100,000 MXN.",
        "minimum": 0
      },
      "limit": {
        "type": "integer",
        "description": "Número máximo de resultados a retornar (1-1000). Por defecto: 50. Usa un límite mayor cuando el usuario pida 'todas', 'muchas' o mencione un número específico de resultados.",
        "minimum": 1,
        "maximum": 1000,
        "default": 50
      },
      "offset": {
        "type": "integer",
        "description": "Número de resultados a saltar (para paginación). Por defecto: 0. Usa cuando el usuario pida la 'siguiente página', 'más resultados', o especifique un número de página.",
        "minimum": 0,
        "default": 0
      }
    },
    "required": []
  }
}
```

---

## 🎯 Casos de Uso y Ejemplos

### Caso 1: Búsqueda Simple por Etapa

**Petición del usuario**:
> "Muéstrame las ofertas en seguimiento"

**Interpretación**:
- Usuario pide ofertas en una etapa específica
- Palabra clave: "seguimiento" → `etapa = "Seguimiento"`

**Llamada API**:
```
GET /api/v1/ofertas?etapa=Seguimiento
```

**Parámetros Gemini**:
```json
{
  "etapa": "Seguimiento"
}
```

---

### Caso 2: Búsqueda por Cliente (Nombre Completo)

**Petición del usuario**:
> "Busca las ofertas de Juan Pérez"

**Interpretación**:
- Usuario busca por nombre de cliente
- Nombre completo: "Juan Pérez" → `cliente_nombre = "Juan Pérez"`

**Llamada API**:
```
GET /api/v1/ofertas?cliente_nombre=Juan Pérez
```

**Parámetros Gemini**:
```json
{
  "cliente_nombre": "Juan Pérez"
}
```

---

### Caso 3: Búsqueda por Cliente (Nombre Parcial)

**Petición del usuario**:
> "Quiero ver las ofertas de María"

**Interpretación**:
- Usuario busca por nombre parcial
- La API hace búsqueda difusa palabra por palabra
- "María" → `cliente_nombre = "María"`

**Llamada API**:
```
GET /api/v1/ofertas?cliente_nombre=María
```

**Parámetros Gemini**:
```json
{
  "cliente_nombre": "María"
}
```

---

### Caso 4: Búsqueda por Sucursal

**Petición del usuario**:
> "Dame las ofertas de la sucursal de Morelia"

**Interpretación**:
- Usuario busca por localización/sucursal
- Palabra clave: "Morelia" → `sucursal_nombre = "Morelia"`
- ⚠️ IMPORTANTE: Verificar que usuario tenga nivel 1-4

**Llamada API**:
```
GET /api/v1/ofertas?sucursal_nombre=Morelia
```

**Parámetros Gemini**:
```json
{
  "sucursal_nombre": "Morelia"
}
```

**Nota**: Si el usuario NO tiene nivel 1-4, la API retornará error 403. Informa al usuario que no tiene permisos para filtrar por sucursal.

---

### Caso 5: Rango de Fechas

**Petición del usuario**:
> "Muéstrame las ofertas de enero de 2024"

**Interpretación**:
- Usuario pide ofertas de un mes específico
- "enero de 2024" → `fecha_desde = "2024-01-01"` y `fecha_hasta = "2024-01-31"`

**Llamada API**:
```
GET /api/v1/ofertas?fecha_desde=2024-01-01&fecha_hasta=2024-01-31
```

**Parámetros Gemini**:
```json
{
  "fecha_desde": "2024-01-01",
  "fecha_hasta": "2024-01-31"
}
```

---

### Caso 6: Rango de Montos

**Petición del usuario**:
> "Busca ofertas mayores a 50 mil pesos"

**Interpretación**:
- Usuario pide ofertas con monto mínimo
- "mayores a 50 mil" → `monto_min = 50000`

**Llamada API**:
```
GET /api/v1/ofertas?monto_min=50000
```

**Parámetros Gemini**:
```json
{
  "monto_min": 50000
}
```

---

### Caso 7: Filtros Combinados (Complejo)

**Petición del usuario**:
> "Quiero ver las ofertas autorizadas de la sucursal Vento Morelia con montos mayores a 30 mil del último trimestre"

**Interpretación**:
- "autorizadas" → `etapa = "Autorización"`
- "Vento Morelia" → `sucursal_nombre = "Vento Morelia"`
- "mayores a 30 mil" → `monto_min = 30000`
- "último trimestre" → calcular fecha_desde y fecha_hasta (ej: Oct-Dic 2024)

**Llamada API**:
```
GET /api/v1/ofertas?etapa=Autorización&sucursal_nombre=Vento Morelia&monto_min=30000&fecha_desde=2024-10-01&fecha_hasta=2024-12-31
```

**Parámetros Gemini**:
```json
{
  "etapa": "Autorización",
  "sucursal_nombre": "Vento Morelia",
  "monto_min": 30000,
  "fecha_desde": "2024-10-01",
  "fecha_hasta": "2024-12-31"
}
```

---

### Caso 8: Paginación

**Petición del usuario** (después de ver 50 resultados):
> "Muéstrame más resultados"

**Interpretación**:
- Usuario quiere la siguiente página
- Mantener filtros anteriores
- Incrementar offset: `offset = 50`

**Llamada API**:
```
GET /api/v1/ofertas?offset=50&limit=50
```

**Parámetros Gemini**:
```json
{
  "offset": 50,
  "limit": 50
}
```

---

### Caso 9: Búsqueda por Distribuidor

**Petición del usuario**:
> "Dame las ofertas de Italika"

**Interpretación**:
- Usuario busca por marca/distribuidor
- "Italika" → `distribuidor_nombre = "Italika"`
- ⚠️ IMPORTANTE: Verificar que usuario tenga nivel 1-4

**Llamada API**:
```
GET /api/v1/ofertas?distribuidor_nombre=Italika
```

**Parámetros Gemini**:
```json
{
  "distribuidor_nombre": "Italika"
}
```

---

### Caso 10: Estado Específico

**Petición del usuario**:
> "Consulta las ofertas canceladas"

**Interpretación**:
- Usuario pide ofertas con estatus específico
- "canceladas" → `estatus = "Cancelado"`

**Llamada API**:
```
GET /api/v1/ofertas?estatus=Cancelado
```

**Parámetros Gemini**:
```json
{
  "estatus": "Cancelado"
}
```

---

## 🔐 Consideraciones de Seguridad RBAC

**IMPORTANTE**: La API aplica automáticamente Row-Level Security (RLS) basado en el nivel de acceso del usuario:

| Nivel | Rol | Filtros Permitidos |
|-------|-----|-------------------|
| 1-2 | Dirección | Todos los filtros, todas las ofertas |
| 3-4 | Regional/Divisional | Todos los filtros, solo región asignada |
| 5-6 | Supervisión | Todos los filtros, solo sucursales supervisadas |
| 7 | Análisis | Todos los filtros, solo área funcional |
| 8-9 | Operaciones | Solo `cliente_nombre`, `etapa`, `estatus`, `fecha_*`, `monto_*` - Solo sus propias ofertas |

### Restricciones por Nivel:

**Usuarios nivel 8-9 NO pueden usar**:
- `sucursal_nombre` → Retorna error 403
- `distribuidor_nombre` → Retorna error 403

**Si el agente detecta que el usuario intenta usar un filtro no permitido**:
1. No incluir ese parámetro en la llamada
2. Informar al usuario: "No tienes permisos para filtrar por [sucursal/distribuidor]. Mostrando solo tus ofertas asignadas."

---

## 📊 Estructura de Respuesta

```json
{
  "status": "success",
  "count": 42,
  "data": [
    {
      "id_oferta": 12345,
      "numero_oferta": "OF-2024-001234",
      "fecha_apertura": "2024-01-15",
      "etapa": "Autorización",
      "estatus": "Activo",
      "monto_financiar": 75000.00,
      "sucursal": "Vento Morelia Chapultepec",
      "cliente": "Juan Pérez García",
      "distribuidor": "Italika Guadalajara"
    }
    // ... más ofertas
  ],
  "filters_applied": {
    "username": "usuario@example.com",
    "nivel": 5,
    "jerarquia": "Supervisor - Zona Centro"
  }
}
```

**Campos importantes**:
- `count`: Número total de ofertas retornadas
- `data`: Array de ofertas con información básica
- `filters_applied.nivel`: Nivel de acceso del usuario (útil para debugging)

---

## 🎨 Vocabulario y Mapeo de Términos

Para ayudar a Gemini a interpretar lenguaje natural:

### Etapas (workflow):
| Términos del usuario | Valor API |
|---------------------|-----------|
| "en captura", "siendo capturadas", "nuevas" | `"Captura"` |
| "en autorización", "pendientes de aprobar", "por autorizar" | `"Autorización"` |
| "entregadas", "finalizadas", "completadas" | `"Entrega"` |
| "en seguimiento", "monitoreando" | `"Seguimiento"` |

### Estados (estatus):
| Términos del usuario | Valor API |
|---------------------|-----------|
| "activas", "vigentes", "abiertas" | `"Activo"` |
| "canceladas", "anuladas" | `"Cancelado"` |
| "rechazadas", "denegadas" | `"Rechazado"` |

### Fechas:
| Términos del usuario | Cálculo |
|---------------------|---------|
| "hoy" | fecha_desde = fecha_hasta = HOY |
| "esta semana" | fecha_desde = lunes de esta semana, fecha_hasta = domingo |
| "este mes" | fecha_desde = día 1 del mes, fecha_hasta = último día del mes |
| "último trimestre" | fecha_desde = inicio del trimestre anterior, fecha_hasta = fin |
| "este año" | fecha_desde = 2024-01-01, fecha_hasta = 2024-12-31 |

### Montos:
| Términos del usuario | Parámetro |
|---------------------|-----------|
| "mayores a X", "más de X", "desde X" | `monto_min = X` |
| "menores a X", "menos de X", "hasta X" | `monto_max = X` |
| "entre X y Y" | `monto_min = X` y `monto_max = Y` |

---

## 🚨 Manejo de Errores

### Error 403 (Forbidden)
```json
{
  "status": "error",
  "message": "No tienes permisos para filtrar por sucursal (nivel requerido: 1-4)"
}
```

**Acción del agente**: Informar al usuario que no tiene permisos e intentar reformular la consulta sin ese filtro.

### Error 404 (Not Found)
```json
{
  "status": "error",
  "message": "Sucursal 'XYZ' no encontrada"
}
```

**Acción del agente**: Informar al usuario que no se encontró la entidad y sugerir verificar el nombre.

### Sin resultados (200 OK pero count=0)
```json
{
  "status": "success",
  "count": 0,
  "data": []
}
```

**Acción del agente**: Informar al usuario que no hay ofertas que cumplan los criterios e sugerir ampliar los filtros.

---

## 💡 Mejores Prácticas para el Agente

1. **Siempre confirmar antes de buscar**: Antes de hacer la llamada, resume al usuario qué filtros vas a aplicar.

   > "Voy a buscar ofertas autorizadas de la sucursal Vento Morelia con montos mayores a $30,000 del último trimestre..."

2. **Manejo inteligente de fechas**: Si el usuario dice "hoy", "esta semana", calcula las fechas automáticamente basándote en la fecha actual.

3. **Normalizar montos**: Si el usuario dice "50 mil pesos", convierte a `50000`. Si dice "$50k", también convierte a `50000`.

4. **Búsqueda incremental**: Si una búsqueda no da resultados, sugiere relajar los filtros.

   > "No encontré ofertas de 'Juan Pérez' en esta sucursal. ¿Quieres buscar sin filtrar por sucursal?"

5. **Respetar permisos**: Si detectas que el usuario intenta usar un filtro prohibido para su nivel, explícale amablemente.

6. **Resultados claros**: Al mostrar resultados, presenta la información de forma estructurada y legible:
   ```
   Encontré 42 ofertas:

   1. OF-2024-001234 - Juan Pérez - $75,000 - Autorización
   2. OF-2024-001235 - María López - $50,000 - Entrega
   ...
   ```

7. **Paginación proactiva**: Si hay muchos resultados (>50), ofrece automáticamente ver más:

   > "Mostrando los primeros 50 resultados. ¿Quieres ver más?"

---

## 🔧 Configuración del Agente

### Headers Requeridos:
```
X-RBAC-Filters: <base64-encoded-json>
```

**IMPORTANTE**: El header `X-RBAC-Filters` contiene la información del usuario (nivel, jerarquía, permisos). El agente debe obtener este header del contexto de autenticación del usuario.

### Ejemplo de flujo completo:

1. Usuario autenticado → Sistema genera `X-RBAC-Filters`
2. Usuario hace petición: "Muéstrame ofertas de María"
3. Agente interpreta: `cliente_nombre = "María"`
4. Agente construye URL: `/api/v1/ofertas?cliente_nombre=María`
5. Agente hace request con header `X-RBAC-Filters`
6. API aplica RBAC automáticamente
7. Agente recibe respuesta filtrada
8. Agente presenta resultados al usuario

---

## 📝 Notas Técnicas

- **Encoding de parámetros**: Siempre URL-encode los valores de parámetros (espacios → `%20`, etc.)
- **Case sensitivity**: Los valores de `etapa` y `estatus` son case-sensitive (primera letra mayúscula)
- **Búsqueda difusa**: `cliente_nombre` y `sucursal_nombre` usan ILIKE (insensible a mayúsculas) y búsqueda palabra por palabra
- **Performance**: Limita los resultados iniciales a 50 para mejor performance
- **Timeout**: La API tiene timeout de 30 segundos para queries complejas

---

## ✅ Checklist de Implementación

Antes de hacer una llamada, verifica:

- [ ] Interpreté correctamente la intención del usuario
- [ ] Los parámetros están en el formato correcto (fechas: YYYY-MM-DD, montos: números)
- [ ] Verifiqué que el usuario tiene permisos para los filtros que voy a usar
- [ ] Consideré el contexto de conversaciones previas (paginación, filtros anteriores)
- [ ] Tengo el header `X-RBAC-Filters` configurado
- [ ] Preparé un mensaje claro para mostrar los resultados al usuario

---

**Última actualización**: 2026-01-06
**Versión del documento**: 1.0
