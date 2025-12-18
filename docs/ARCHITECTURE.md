# Project Architecture - mk-srv-apification

## 📁 Layered Architecture

This project follows a **clean layered architecture** with separation of concerns:

```
┌─────────────────────────────────────────────┐
│          API Layer (FastAPI Routes)         │  ← HTTP endpoints
├─────────────────────────────────────────────┤
│         Service Layer (Business Logic)      │  ← Business rules, RBAC
├─────────────────────────────────────────────┤
│       Repository Layer (Data Access)        │  ← Database queries
├─────────────────────────────────────────────┤
│          Models (SQLAlchemy ORM)            │  ← Database entities
└─────────────────────────────────────────────┘
```

## 🏗️ Directory Structure

```
app/
├── api/                    # API Layer
│   └── v1/
│       ├── routes/         # HTTP endpoints
│       │   ├── ofertas.py  # Oferta endpoints
│       │   └── health.py   # Health check
│       └── router.py       # Route aggregator
│
├── services/              # Service Layer (NEW)
│   ├── __init__.py
│   └── oferta_service.py  # Oferta business logic
│
├── repositories/          # Repository Layer (NEW)
│   ├── __init__.py
│   └── oferta_repository.py  # Oferta data access
│
├── models/                # Data Models
│   ├── base.py            # Base classes & mixins
│   ├── oferta.py          # Oferta model
│   ├── persona.py         # Persona model
│   ├── usuario.py         # Usuario model
│   └── ...                # Other models
│
├── core/                  # Core utilities
│   ├── config.py          # Configuration
│   ├── database.py        # DB connection
│   ├── logging.py         # Logging setup
│   └── rbac/              # RBAC security
│       ├── rbac_filter.py # Row-Level Security
│       └── __init__.py
│
└── main.py               # FastAPI app entry point
```

## 🔄 Request Flow

### Example: GET /api/v1/ofertas?etapa=Captura

```
1. HTTP Request
   ↓
2. API Route (ofertas.py)
   - Extract query parameters
   - Inject OfertaService via dependency
   ↓
3. Service Layer (oferta_service.py)
   - Validate business rules
   - Apply RBAC context
   - Build query filters
   - Call repository
   ↓
4. Repository Layer (oferta_repository.py)
   - Build SQL query
   - Execute query
   - Return raw data
   ↓
5. Service Layer
   - Transform data to DTO
   - Return response
   ↓
6. API Route
   - Return JSON response
```

## 📦 Layer Responsibilities

### 1. API Layer (`app/api/v1/routes/`)

**Responsibility**: Handle HTTP concerns

- Receive HTTP requests
- Extract query parameters
- Validate request format
- Inject dependencies (service, RBAC filters)
- Return HTTP responses

**Example**:
```python
@router.get("/ofertas")
async def get_ofertas(
    etapa: str | None = Query(None),
    service: OfertaService = Depends(get_oferta_service)
):
    return await service.get_ofertas(etapa=etapa)
```

**Rules**:
- ❌ NO business logic
- ❌ NO direct database access
- ❌ NO data transformations
- ✅ Only HTTP/REST concerns

### 2. Service Layer (`app/services/`)

**Responsibility**: Business logic and orchestration

- Enforce business rules
- Apply RBAC/security
- Orchestrate repository calls
- Transform data to DTOs
- Handle complex workflows
- Logging and monitoring

**Example**:
```python
class OfertaService:
    async def get_ofertas(self, etapa: str = None, limit: int = 100):
        # 1. Build query via repository
        stmt = self.repository.build_base_query()

        # 2. Apply business filters
        if etapa:
            stmt = self.repository.add_etapa_filter(stmt, etapa)

        # 3. Apply RBAC (security)
        stmt = self.rbac.apply_to_ofertas_query(stmt)

        # 4. Execute via repository
        ofertas = await self.repository.get_all(stmt, limit)

        # 5. Transform to DTO
        return self._transform_to_dto(ofertas)
```

**Rules**:
- ✅ Business logic here
- ✅ RBAC enforcement
- ✅ Call repositories
- ❌ NO SQL queries directly
- ❌ NO HTTP concerns

### 3. Repository Layer (`app/repositories/`)

**Responsibility**: Data access

- Build SQL queries
- Execute database operations
- Return raw ORM entities
- No business logic
- No data transformations

**Example**:
```python
class OfertaRepository:
    def build_base_query(self) -> Select:
        return select(Oferta)

    def add_etapa_filter(self, stmt: Select, etapa: str) -> Select:
        return stmt.where(Oferta.etapa == etapa)

    async def get_all(self, stmt: Select, limit: int) -> List[Oferta]:
        stmt = stmt.limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()
```

**Rules**:
- ✅ SQL/ORM queries
- ✅ Database operations
- ❌ NO business logic
- ❌ NO security logic
- ❌ NO transformations

### 4. Models Layer (`app/models/`)

**Responsibility**: Database schema

- Define database tables
- Define relationships
- Column definitions
- Constraints

**Example**:
```python
class Oferta(Base):
    __tablename__ = 'oferta'

    id_oferta: Mapped[int] = mapped_column(primary_key=True)
    etapa: Mapped[str | None] = mapped_column(String(50))
    fk_persona: Mapped[int] = mapped_column(ForeignKey('persona.pk_persona'))
```

## 🔐 RBAC Integration

RBAC is enforced at the **Service Layer**:

```python
# In OfertaService.__init__
self.rbac = RBACFilter(rbac_filters)

# In OfertaService.get_ofertas
stmt = self.rbac.apply_to_ofertas_query(stmt)  # ← Row-Level Security
```

This ensures:
- All data access is filtered by user permissions
- Cannot bypass RBAC by calling repository directly
- Centralized security enforcement

## ✅ Benefits of This Architecture

### 1. **Separation of Concerns**
- Each layer has a single responsibility
- Easy to understand and maintain
- Changes in one layer don't affect others

### 2. **Testability**
```python
# Test service without API
service = OfertaService(mock_db, rbac_filters)
result = await service.get_ofertas(etapa="Captura")

# Test repository without service
repo = OfertaRepository(mock_db)
ofertas = await repo.get_all(stmt)
```

### 3. **Reusability**
- Services can be used by multiple API endpoints
- Repositories can be used by multiple services
- Same business logic for REST API, GraphQL, gRPC, etc.

### 4. **RBAC Enforcement**
- Security enforced at service layer
- Cannot accidentally bypass security
- Easy to audit

### 5. **Easy to Extend**
Adding new endpoints:
```python
# 1. Add method to repository (if needed)
# 2. Add method to service with business logic
# 3. Add endpoint that calls service
```

## 📝 Adding New Entities

To add a new entity (e.g., `Persona`):

### 1. Create Repository
```python
# app/repositories/persona_repository.py
class PersonaRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, id: int) -> Persona | None:
        stmt = select(Persona).where(Persona.pk_persona == id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
```

### 2. Create Service
```python
# app/services/persona_service.py
class PersonaService:
    def __init__(self, db: AsyncSession, rbac_filters: dict):
        self.repository = PersonaRepository(db)
        self.rbac = RBACFilter(rbac_filters)

    async def get_persona(self, id: int) -> dict:
        persona = await self.repository.get_by_id(id)
        # Apply business logic, RBAC, transformations
        return self._to_dto(persona)
```

### 3. Create API Route
```python
# app/api/v1/routes/personas.py
@router.get("/personas/{id}")
async def get_persona(
    id: int,
    service: PersonaService = Depends(get_persona_service)
):
    return await service.get_persona(id)
```

## 🎯 Best Practices

1. **Keep routes thin**: API routes should only handle HTTP concerns
2. **Business logic in services**: All business rules go in service layer
3. **Data access in repositories**: All SQL queries in repository layer
4. **RBAC at service layer**: Security enforcement in services
5. **DTOs for responses**: Transform ORM models to dictionaries in services
6. **Dependency injection**: Use FastAPI's `Depends()` for services
7. **Async all the way**: Use `async/await` throughout the stack

## 🔄 Migration from Old Structure

### Before (monolithic routes):
```python
# All in one file
@router.get("/ofertas")
async def get_ofertas(...):
    # HTTP concerns
    # Business logic
    # RBAC enforcement
    # SQL queries
    # Data transformation
    return response
```

### After (layered):
```python
# Route: HTTP only
@router.get("/ofertas")
async def get_ofertas(service: OfertaService = Depends(...)):
    return await service.get_ofertas()

# Service: Business logic + RBAC
class OfertaService:
    async def get_ofertas(self):
        stmt = self.repository.build_query()
        stmt = self.rbac.apply_filters(stmt)
        data = await self.repository.get_all(stmt)
        return self._to_dto(data)

# Repository: Data access only
class OfertaRepository:
    async def get_all(self, stmt):
        result = await self.db.execute(stmt)
        return result.scalars().all()
```

## 📚 Related Documentation

- `RBAC_IMPLEMENTATION_SUMMARY.md` - RBAC implementation details
- `RBAC_ENTERPRISE_SOLUTION.md` - Complete RBAC architecture
- `app/models/README.md` - Database models documentation

---

**Architecture Status**: ✅ **IMPLEMENTED**

This architecture provides a solid foundation for:
- Scalable API development
- Maintainable codebase
- Testable components
- Secure data access with RBAC
