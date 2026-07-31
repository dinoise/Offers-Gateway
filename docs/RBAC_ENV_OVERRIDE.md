# RBAC Configuration via Environment Variables

Guía para configurar RBAC usando variables de entorno.

## 📋 Índice

- [Introducción](#introducción)
- [Sintaxis de Variables](#sintaxis-de-variables)
- [Data Scope Mapping](#data-scope-mapping)
- [Geographic Scope Mapping](#geographic-scope-mapping)
- [Resource Access Matrix](#resource-access-matrix)
- [Ejemplos Comunes](#ejemplos-comunes)
- [Testing](#testing)

## Introducción

Todas las configuraciones RBAC en `rbac_models.py` pueden ser sobrescritas usando variables de entorno con el prefijo `RBAC_`.

### Ventajas

✅ **Diferentes configs por ambiente** (dev/staging/prod)
✅ **No modificar código** para cambios de configuración
✅ **Deployment flexible** con Docker/Kubernetes
✅ **Testing fácil** con configs custom

## Sintaxis de Variables

### Campos Simples
```bash
RBAC_VERSION=2.0
RBAC_DESCRIPTION=Production Config
```

### Campos Nested (usar `__`)
```bash
# Para acceder a fields nested, usar doble underscore
RBAC_DATA_SCOPE_MAPPING__DEFAULT_SCOPE=custom_scope
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3]
```

### Formato JSON (para Dicts)
```bash
# Para Dict[int, str], usar JSON válido
RBAC_DATA_SCOPE_MAPPING__LEVEL_TO_SCOPE='{"1":"national","2":"regional"}'
```

### Formato Lista (para List[int])
```bash
# Para List[int], usar formato JSON array
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3,4,5]
```

## Data Scope Mapping

### Estructura

```python
class DataScopeMapping(BaseModel):
    level_to_scope: Dict[int, str]  # Mapeo nivel → scope
    default_scope: str              # Scope por defecto
```

### Variables Disponibles

```bash
# Override completo del mapping
RBAC_DATA_SCOPE_MAPPING__LEVEL_TO_SCOPE='{"1":"national","2":"regional","3":"divisional"}'

# Cambiar solo el default
RBAC_DATA_SCOPE_MAPPING__DEFAULT_SCOPE=restricted
```

### Ejemplos

#### Ejemplo 1: Cambiar scope de nivel 5
```bash
# .env
RBAC_DATA_SCOPE_MAPPING__LEVEL_TO_SCOPE='{
  "1":"national",
  "2":"national_by_area",
  "3":"multi_regional",
  "4":"single_region",
  "5":"custom_supervision",
  "6":"operational",
  "7":"functional_area",
  "8":"personal_clients",
  "9":"limited_functional"
}'
```

#### Ejemplo 2: Default más restrictivo
```bash
# .env
RBAC_DATA_SCOPE_MAPPING__DEFAULT_SCOPE=no_access
```

## Geographic Scope Mapping

### Estructura

```python
class GeographicScopeMapping(BaseModel):
    national: List[int]       # Niveles con scope nacional
    divisional: List[int]     # Niveles con scope divisional
    regional: List[int]       # Niveles con scope regional
    multi_branch: List[int]   # Niveles con scope multi-sucursal
    single_branch: List[int]  # Niveles con scope single-sucursal
```

### Variables Disponibles

```bash
RBAC_GEOGRAPHIC_SCOPE_MAPPING__NATIONAL=[1,2]
RBAC_GEOGRAPHIC_SCOPE_MAPPING__DIVISIONAL=[3]
RBAC_GEOGRAPHIC_SCOPE_MAPPING__REGIONAL=[4]
RBAC_GEOGRAPHIC_SCOPE_MAPPING__MULTI_BRANCH=[5,6]
RBAC_GEOGRAPHIC_SCOPE_MAPPING__SINGLE_BRANCH=[7,8,9]
```

### Ejemplos

#### Ejemplo 1: Expandir acceso nacional a nivel 3
```bash
# .env
RBAC_GEOGRAPHIC_SCOPE_MAPPING__NATIONAL=[1,2,3]
RBAC_GEOGRAPHIC_SCOPE_MAPPING__DIVISIONAL=[4]
```

#### Ejemplo 2: Solo nivel 1 tiene acceso nacional
```bash
# .env
RBAC_GEOGRAPHIC_SCOPE_MAPPING__NATIONAL=[1]
RBAC_GEOGRAPHIC_SCOPE_MAPPING__DIVISIONAL=[2,3]
```

## Resource Access Matrix

### Estructura

```python
class ResourceAccessMatrix(BaseModel):
    ofertas: List[int]           # Niveles con acceso a ofertas
    personas: List[int]          # Niveles con acceso a personas
    financial_data: List[int]    # Niveles con acceso a data financiera
    sensitive_metrics: List[int] # Niveles con acceso a métricas sensibles
    analytical_tools: List[int]  # Niveles con acceso a herramientas
    default_access: List[int]    # Acceso default para recursos no especificados
```

### Variables Disponibles

```bash
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3,4,5,6,7,8]
RBAC_RESOURCE_ACCESS_MATRIX__PERSONAS=[1,2,3,4,5,6,7,8]
RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA=[1,2,3]
RBAC_RESOURCE_ACCESS_MATRIX__SENSITIVE_METRICS=[1,2,3,4,5]
RBAC_RESOURCE_ACCESS_MATRIX__ANALYTICAL_TOOLS=[1,2,3,4,5,6,7]
RBAC_RESOURCE_ACCESS_MATRIX__DEFAULT_ACCESS=[1,2,3,4,5,6,7,8,9]
```

### Ejemplos

#### Ejemplo 1: Solo dirección puede ver ofertas (producción restrictiva)
```bash
# .env.production
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3]
RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA=[1]
```

#### Ejemplo 2: Ambiente de desarrollo - acceso amplio
```bash
# .env.development
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3,4,5,6,7,8,9]
RBAC_RESOURCE_ACCESS_MATRIX__PERSONAS=[1,2,3,4,5,6,7,8,9]
RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA=[1,2,3,4,5]
```

#### Ejemplo 3: Agregar nuevo tipo de recurso
```bash
# Si agregas un nuevo recurso, puedes controlarlo vía env
RBAC_RESOURCE_ACCESS_MATRIX__CUSTOM_REPORTS=[1,2,3,4,5]
```

## Ejemplos Comunes

### Escenario 1: Ambiente de Staging
```bash
# .env.staging
ENVIRONMENT=staging

# RBAC más permisivo para testing
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3,4,5,6,7,8]
RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA=[1,2,3,4]
RBAC_DATA_SCOPE_MAPPING__DEFAULT_SCOPE=multi_branch
```

### Escenario 2: Producción Restrictiva
```bash
# .env.production
ENVIRONMENT=production

# RBAC restrictivo
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3,4,5,6]
RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA=[1,2]
RBAC_RESOURCE_ACCESS_MATRIX__SENSITIVE_METRICS=[1,2,3]
RBAC_DATA_SCOPE_MAPPING__DEFAULT_SCOPE=personal_clients
```

### Escenario 3: Demo/Testing
```bash
# .env.demo
ENVIRONMENT=development

# TODO abierto para demos
RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3,4,5,6,7,8,9]
RBAC_RESOURCE_ACCESS_MATRIX__PERSONAS=[1,2,3,4,5,6,7,8,9]
RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA=[1,2,3,4,5,6,7,8,9]
RBAC_GEOGRAPHIC_SCOPE_MAPPING__NATIONAL=[1,2,3,4,5,6,7,8,9]
```

### Escenario 4: Docker Compose
```yaml
# docker-compose.yml
services:
  api:
    environment:
      - RBAC_VERSION=1.0-docker
      - RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS=[1,2,3,4,5]
      - RBAC_DATA_SCOPE_MAPPING__DEFAULT_SCOPE=operational
```

### Escenario 5: Kubernetes ConfigMap
```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: rbac-config
data:
  RBAC_VERSION: "1.0-k8s"
  RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS: "[1,2,3,4,5,6]"
  RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA: "[1,2,3]"
```

## Testing

### Test con Config Custom

```python
# tests/test_rbac_override.py
import os
from app.core.rbac_models import RBACSettings, ResourceAccessMatrix

def test_override_via_env():
    # Set env var
    os.environ['RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS'] = '[1,2,3]'

    # Load settings (will read from env)
    settings = RBACSettings()

    # Verify override worked
    assert settings.resource_access_matrix.ofertas == [1, 2, 3]

    # Cleanup
    del os.environ['RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS']


def test_custom_config():
    # Create custom config
    custom_matrix = ResourceAccessMatrix(
        ofertas=[1, 2],  # Solo dirección
        financial_data=[1]  # Solo nivel 1
    )

    custom_settings = RBACSettings(
        resource_access_matrix=custom_matrix
    )

    # Verify
    assert custom_settings.resource_access_matrix.ofertas == [1, 2]
```

### Verificar Config Actual

```python
# Script para verificar config actual
from app.core.rbac_models import get_rbac_settings

settings = get_rbac_settings()

print("=== RBAC Configuration ===")
print(f"Version: {settings.version}")
print(f"\nOfertas access: {settings.resource_access_matrix.ofertas}")
print(f"Financial data access: {settings.resource_access_matrix.financial_data}")
print(f"\nData scope mapping:")
for level, scope in settings.data_scope_mapping.level_to_scope.items():
    print(f"  Level {level}: {scope}")
```

## Troubleshooting

### Error: "Validation error"

**Problema**: Pydantic no puede parsear el valor.

```bash
# ❌ Incorrecto (comillas faltantes)
RBAC_DATA_SCOPE_MAPPING__LEVEL_TO_SCOPE={1:national}

# ✅ Correcto (JSON válido)
RBAC_DATA_SCOPE_MAPPING__LEVEL_TO_SCOPE='{"1":"national"}'
```

### Error: "Field required"

**Problema**: Falta un campo requerido.

**Solución**: Todos los campos tienen defaults, este error no debería ocurrir. Verificar sintaxis.

### Los cambios no se aplican

**Problema**: Settings ya fueron cargados antes de setear env var.

**Solución**: Setear env vars ANTES de importar el módulo:

```python
# ❌ Incorrecto
from app.core.rbac_models import get_rbac_settings
os.environ['RBAC_VERSION'] = '2.0'  # Demasiado tarde
settings = get_rbac_settings()

# ✅ Correcto
import os
os.environ['RBAC_VERSION'] = '2.0'  # Antes del import
from app.core.rbac_models import get_rbac_settings
settings = get_rbac_settings()
```

## Referencias

- [Pydantic Settings Documentation](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [FastAPI Environment Variables](https://fastapi.tiangolo.com/advanced/settings/)
- `app/core/rbac_models.py` - Definición de modelos
- `app/core/rbac_config.py` - Uso de configuración
- `.env.example` - Ejemplos de variables

## Resumen

| Configuración | Variable | Ejemplo |
|---------------|----------|---------|
| **Version** | `RBAC_VERSION` | `1.0` |
| **Data Scope Default** | `RBAC_DATA_SCOPE_MAPPING__DEFAULT_SCOPE` | `personal_clients` |
| **Geographic National** | `RBAC_GEOGRAPHIC_SCOPE_MAPPING__NATIONAL` | `[1,2]` |
| **Ofertas Access** | `RBAC_RESOURCE_ACCESS_MATRIX__OFERTAS` | `[1,2,3,4,5,6,7,8]` |
| **Financial Data** | `RBAC_RESOURCE_ACCESS_MATRIX__FINANCIAL_DATA` | `[1,2,3]` |

**Usa el prefijo `RBAC_` + doble underscore `__` para campos nested.**
