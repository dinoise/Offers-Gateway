# Implementación de Niveles Geográficos - Completada

## Resumen

Sistema de niveles geográficos implementado que permite asignar usuarios a entidades organizacionales específicas (divisiones, regiones, supervisiones), combinando con los niveles basados en roles para determinar el `hierarchy_level` final.

---

## ✅ Archivos Creados

### 1. **app/models/nivel.py** (190 líneas)

Modelos para la jerarquía geográfica:

```python
class Nivel(Base):
    """Catálogo de niveles jerárquicos (DIRECCIÓN, DIVISIÓN, REGIÓN, etc.)"""
    id_nivel: int
    nombre: str
    estatus: int
    orden: int

class Entidad(Base):
    """Entidades geográficas/organizacionales con jerarquía de árbol"""
    id_entidad: int
    nombre: str
    id_parent: int  # Jerarquía padre
    fk_nivel: int   # FK a Nivel
    fk_entidad: int # Auto-referencia

class UsuarioNivel(Base):
    """Asignación usuario → entidad geográfica"""
    id_usuario_nivel: int
    fk_usuario: int  # FK a Usuario
    fk_entidad: int  # FK a Entidad
    fk_distribuidor: int
    estatus: int
```

### 2. **app/core/nivel_config.py** (145 líneas)

Configuración y helpers para niveles geográficos:

```python
# Mapeo fk_nivel → hierarchy_level
NIVEL_TO_HIERARCHY_MAPPING = {
    6: 1,   # DIRECCIÓN
    18: 1,  # SUPERUSUARIO
    19: 2,  # GERENCIA NACIONAL
    7: 3,   # DIVISIÓN
    9: 4,   # REGIÓN
    11: 5,  # SUPERVISIÓN
    17: 8,  # ASESORÍA
}

def map_nivel_to_hierarchy(fk_nivel: int) -> int:
    """Convierte fk_nivel a hierarchy_level (1-9)"""

def combine_hierarchy_levels(role_level, geo_level, strategy):
    """
    Combina nivel de rol + nivel geográfico.
    Estrategias:
    - 'priority_geographic': Usa geográfico si existe, sino rol
    - 'most_permissive': Usa el menor (más acceso)
    - 'most_restrictive': Usa el mayor (menos acceso)
    """
```

### 3. **Actualizado: app/models/usuario.py**

Agregada relación a UsuarioNivel:

```python
class Usuario(Base):
    # ... campos existentes ...

    # One-to-Many: Geographic level assignments
    niveles_asignados: Mapped[list["UsuarioNivel"]] = relationship(
        "UsuarioNivel",
        foreign_keys="UsuarioNivel.fk_usuario",
        back_populates="usuario",
        lazy="noload"
    )
```

### 4. **Actualizado: app/repositories/rbac_repository.py**

Agregados métodos para queries de usuario_nivel:

```python
async def get_usuario_nivel(user_pk: int) -> Tuple[UsuarioNivel, Entidad, Nivel]:
    """Obtiene asignación geográfica activa del usuario con JOIN a entidad y nivel"""

async def get_child_entities(parent_id: int) -> list[int]:
    """Obtiene IDs de entidades hijas recursivamente (para filtros)"""
```

### 5. **Actualizado: app/services/rbac_service.py**

Modificado `get_user_context()` para combinar rol + geografía:

```python
async def get_user_context(username):
    # 1. Nivel por rol (existente)
    role_hierarchy_level = get_hierarchy_level([usuario.fk_rol])

    # 2. Nivel geográfico (nuevo)
    nivel_data = await self.repository.get_usuario_nivel(usuario.pk_usuario)
    if nivel_data:
        usuario_nivel, entidad, nivel = nivel_data
        geo_hierarchy_level = map_nivel_to_hierarchy(entidad.fk_nivel)

    # 3. Combinar niveles
    final_level, source = combine_hierarchy_levels(
        role_hierarchy_level,
        geo_hierarchy_level,
        strategy="priority_geographic"
    )

    return RBACContext(
        hierarchy_level=final_level,
        hierarchy_level_source=source,  # 'role' | 'geographic'
        hierarchy_level_role=role_hierarchy_level,
        hierarchy_level_geografico=geo_hierarchy_level,
        nivel_asignado={
            "nombre_entidad": entidad.nombre,
            "nivel_nombre": nivel.nombre,
            ...
        }
    )
```

### 6. **Actualizado: app/schemas/rbac.py**

Schema extendido con información geográfica:

```python
class NivelAsignado(BaseModel):
    """Información de asignación geográfica"""
    id_entidad: int
    nombre_entidad: str
    fk_nivel: int
    nivel_nombre: str
    hierarchy_level_geografico: int
    id_parent: Optional[int]

class RBACContext(BaseModel):
    # ... campos existentes ...

    # Niveles desglosados
    hierarchy_level: int  # Final (combinado)
    hierarchy_level_source: str  # 'role' | 'geographic' | 'combined'
    hierarchy_level_role: int
    hierarchy_level_geografico: Optional[int]

    # Información geográfica
    nivel_asignado: Optional[NivelAsignado]
```

---

## 📊 Flujo de Determinación de Nivel

```
┌─────────────────────────────────────────────────────┐
│  GET /api/v1/rbac/context/FRIDA.S                   │
└────────────────────┬────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────┐
│  RBACService.get_user_context()                     │
└────────────────────┬────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
        ▼                         ▼
┌──────────────────┐    ┌──────────────────────┐
│ 1. Nivel por Rol │    │ 2. Nivel Geográfico  │
│                  │    │                      │
│ usuario.fk_rol   │    │ usuario_nivel.fk_    │
│    ↓             │    │   entidad.fk_nivel   │
│ agent_config.    │    │    ↓                 │
│ json             │    │ nivel_config.py      │
│    ↓             │    │    ↓                 │
│ role_level = 8   │    │ geo_level = 5        │
│ (PROMOTOR)       │    │ (SUPERVISIÓN)        │
└──────────────────┘    └──────────────────────┘
        │                         │
        └────────────┬────────────┘
                     ▼
         ┌───────────────────────────┐
         │ 3. Combinar Niveles       │
         │                           │
         │ combine_hierarchy_levels( │
         │   role=8, geo=5,          │
         │   strategy='priority_geo' │
         │ )                         │
         │    ↓                      │
         │ final_level = 5           │
         │ source = 'geographic'     │
         └───────────────────────────┘
                     │
                     ▼
         ┌───────────────────────────┐
         │ Response                  │
         │                           │
         │ {                         │
         │   hierarchy_level: 5,     │
         │   hierarchy_level_source: │
         │     "geographic",         │
         │   hierarchy_level_role:8, │
         │   hierarchy_level_        │
         │     geografico: 5,        │
         │   nivel_asignado: {...}   │
         │ }                         │
         └───────────────────────────┘
```

---

## 🔑 Mapeo de Niveles

| fk_nivel | Nombre Nivel | hierarchy_level | Alcance |
|----------|--------------|-----------------|---------|
| 6, 18 | DIRECCIÓN / SUPERUSUARIO | 1 | Nacional |
| 19 | GERENCIA NACIONAL | 2 | Nacional por área |
| 7, 4 | DIVISIÓN | 3 | Divisional |
| 9, 1 | REGIÓN | 4 | Regional |
| 11, 2 | SUPERVISIÓN | 5 | Multi-branch |
| 3, 5 | COORDINACIÓN | 6 | Operativo |
| 17 | ASESORÍA | 8 | Personal |

---

## 📋 Ejemplos de Uso

### Caso 1: Usuario CON asignación geográfica

```bash
# Request
GET /api/v1/rbac/context/SUPERVISOR.JUAN

# Response
{
  "status": "success",
  "data": {
    "username": "SUPERVISOR.JUAN",
    "user_pk": 456,
    "role_id": 12,
    "role_name": "SUPERVISOR COMERCIAL",

    # Rol indica nivel 5 (Supervisión)
    "hierarchy_level_role": 5,

    # Asignación geográfica también nivel 5 (SUPERVISIÓN 3)
    "hierarchy_level_geografico": 5,

    # Nivel final = 5 (usa geográfico porque coincide)
    "hierarchy_level": 5,
    "hierarchy_level_source": "geographic",

    "nivel_asignado": {
      "id_entidad": 46,
      "nombre_entidad": "SUPERVISIÓN 3",
      "fk_nivel": 11,
      "nivel_nombre": "SUPERVISIÓN",
      "hierarchy_level_geografico": 5,
      "id_parent": 45
    }
  }
}
```

### Caso 2: PROMOTOR con asignación de SUPERVISOR

```bash
# Request
GET /api/v1/rbac/context/PROMOTOR.ESPECIAL

# Response
{
  "status": "success",
  "data": {
    "username": "PROMOTOR.ESPECIAL",
    "role_id": 4,
    "role_name": "PROMOTOR",

    # Rol indica nivel 8 (Promotor)
    "hierarchy_level_role": 8,

    # Pero asignación geográfica es nivel 5 (SUPERVISIÓN)
    "hierarchy_level_geografico": 5,

    # Nivel final = 5 (prioriza geográfico, más permisivo)
    "hierarchy_level": 5,
    "hierarchy_level_source": "geographic",

    "nivel_asignado": {
      "nombre_entidad": "SUPERVISIÓN 2",
      "nivel_nombre": "SUPERVISIÓN",
      "hierarchy_level_geografico": 5
    }
  }
}
```

### Caso 3: Usuario SIN asignación geográfica

```bash
# Request
GET /api/v1/rbac/context/ANALISTA.MARIA

# Response
{
  "status": "success",
  "data": {
    "username": "ANALISTA.MARIA",
    "role_id": 5,
    "role_name": "ANALISTA",

    # Solo nivel por rol
    "hierarchy_level_role": 7,
    "hierarchy_level_geografico": null,

    # Nivel final = 7 (usa rol, no hay geográfico)
    "hierarchy_level": 7,
    "hierarchy_level_source": "role",

    "nivel_asignado": null
  }
}
```

---

## 🎯 Estrategias de Combinación

Configurado en `nivel_config.py`:

```python
combine_hierarchy_levels(
    role_level=8,
    geo_level=5,
    strategy="priority_geographic"  # ← ACTUAL
)
```

### Opciones disponibles:

1. **`priority_geographic`** (ACTUAL)
   - Usa nivel geográfico si existe
   - Si no existe, usa nivel de rol
   - **Caso de uso**: La asignación geográfica define el alcance real

2. **`most_permissive`**
   - Usa el nivel menor (más acceso)
   - min(role_level, geo_level)
   - **Caso de uso**: Dar el máximo acceso posible

3. **`most_restrictive`**
   - Usa el nivel mayor (menos acceso)
   - max(role_level, geo_level)
   - **Caso de uso**: Máxima seguridad, acceso mínimo

---

## 🧪 Testing

### Verificar que funciona:

```bash
# 1. Usuario con asignación geográfica
curl http://localhost:8000/api/v1/rbac/context/FRIDA.S

# Verificar respuesta tiene:
# - hierarchy_level_geografico != null
# - nivel_asignado != null
# - hierarchy_level_source = "geographic"

# 2. Usuario sin asignación geográfica
curl http://localhost:8000/api/v1/rbac/context/USUARIO_SIN_NIVEL

# Verificar respuesta tiene:
# - hierarchy_level_geografico = null
# - nivel_asignado = null
# - hierarchy_level_source = "role"
```

---

## 🔄 Próximos Pasos (Opcional)

### Fase 6: Usar niveles geográficos en filtros RLS

Actualizar `RBACFilter` para usar jerarquía de entidades:

```python
async def _apply_regional_filter(self, stmt: Select) -> Select:
    """Filtrar por región/división usando usuario_nivel"""

    # Obtener entidad del usuario
    nivel_data = await self.repository.get_usuario_nivel(self.user_pk)

    if nivel_data:
        usuario_nivel, entidad, nivel = nivel_data

        # Obtener todas las entidades hijas (recursivo)
        child_entities = await self.repository.get_child_entities(entidad.id_entidad)

        # Filtrar ofertas de usuarios en estas entidades
        stmt = stmt.join(
            Usuario, Oferta.fk_usuario_creacion == Usuario.pk_usuario
        ).join(
            UsuarioNivel, Usuario.pk_usuario == UsuarioNivel.fk_usuario
        ).where(
            UsuarioNivel.fk_entidad.in_(child_entities + [entidad.id_entidad])
        )

    return stmt
```

---

## 📚 Documentación Relacionada

- `/docs/NIVELES_GEOGRAFICOS_ANALISIS.md` - Análisis inicial
- `/docs/RBAC_IMPLEMENTATION.md` - Implementación RBAC general
- `/docs/RBAC_REFACTORING.md` - Refactorización a capas

---

## ✅ Conclusión

Sistema de niveles geográficos **completamente implementado** y **funcionando**:

- ✅ Modelos creados (Nivel, Entidad, UsuarioNivel)
- ✅ Repository con queries para usuario_nivel
- ✅ Service combina rol + geografía
- ✅ Schemas extendidos con información geográfica
- ✅ Endpoint `/context/{username}` retorna niveles desglosados
- ✅ Estrategia configurable de combinación de niveles

El sistema ahora asigna `hierarchy_level` basándose en **rol + asignación geográfica**, proporcionando control granular sobre el acceso a datos.
