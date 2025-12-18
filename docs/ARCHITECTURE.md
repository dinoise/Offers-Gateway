# Project Architecture - mk-srv-apification

## 📁 Layered Architecture

This project follows a **clean layered architecture** with separation of concerns:

```
┌─────────────────────────────────────────────┐
│          API Layer (FastAPI Routes)         │  ← HTTP endpoints
├─────────────────────────────────────────────┤
│        Schemas (Pydantic Models)            │  ← Request/Response validation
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
├── schemas/               # Pydantic Schemas (NEW)
│   ├── __init__.py
│   ├── base.py            # Base response schemas
│   └── oferta.py          # Oferta request/response schemas
│
├── services/              # Service Layer
│   ├── __init__.py
│   └── oferta_service.py  # Oferta business logic
│
├── repositories/          # Repository Layer
│   ├── __init__.py
│   └── oferta_repository.py  # Oferta data access
│
├── models/                # SQLAlchemy Models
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
   - Extract & validate query parameters (Pydantic)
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
   - Return raw SQLAlchemy models
   ↓
5. Service Layer
   - Transform SQLAlchemy models to Pydantic schemas
   - Build response object (OfertaListResponse)
   - Return validated response
   ↓
6. API Route
   - FastAPI validates response against schema
   - Return JSON response (auto-serialized by Pydantic)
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
@router.get(
    "/ofertas",
    response_model=OfertaListResponse  # ← Pydantic schema for validation
)
async def get_ofertas(
    etapa: str | None = Query(None),
    service: OfertaService = Depends(get_oferta_service)
) -> OfertaListResponse:  # ← Type hint for return value
    return await service.get_ofertas(etapa=etapa)
```

**Rules**:
- ❌ NO business logic
- ❌ NO direct database access
- ❌ NO data transformations
- ✅ Only HTTP/REST concerns
- ✅ Use Pydantic schemas for request/response validation

### 2. Schemas Layer (`app/schemas/`)

**Responsibility**: Data validation and serialization

- Define request schemas (input validation)
- Define response schemas (output validation)
- Automatic JSON serialization/deserialization
- API documentation (OpenAPI/Swagger)
- Type safety

**Example**:
```python
# Base response schema
class ResponseBase(BaseModel):
    status: str = Field(..., examples=["success"])

# Oferta response schema
class OfertaSummary(BaseModel):
    id_oferta: int
    etapa: Optional[str]
    precio_moto: Optional[float]

    model_config = ConfigDict(from_attributes=True)

# API response with metadata
class OfertaListResponse(ResponseBase):
    count: int
    data: list[OfertaSummary]
    filters_applied: RBACFiltersInfo
```

**Rules**:
- ✅ Data validation
- ✅ Serialization configuration
- ✅ API documentation
- ❌ NO business logic
- ❌ NO database operations

### 3. Service Layer (`app/services/`)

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
    async def get_ofertas(
        self, etapa: str = None, limit: int = 100
    ) -> OfertaListResponse:  # ← Returns Pydantic schema
        # 1. Build query via repository
        stmt = self.repository.build_base_query()

        # 2. Apply business filters
        if etapa:
            stmt = self.repository.add_etapa_filter(stmt, etapa)

        # 3. Apply RBAC (security)
        stmt = self.rbac.apply_to_ofertas_query(stmt)

        # 4. Execute via repository
        ofertas = await self.repository.get_all(stmt, limit)

        # 5. Transform SQLAlchemy models to Pydantic schemas
        ofertas_data = [OfertaSummary.model_validate(o) for o in ofertas]
        rbac_info = RBACFiltersInfo(**self.rbac.get_filter_summary())

        # 6. Return validated response
        return OfertaListResponse(
            status="success",
            count=len(ofertas_data),
            data=ofertas_data,
            filters_applied=rbac_info
        )
```

**Rules**:
- ✅ Business logic here
- ✅ RBAC enforcement
- ✅ Call repositories
- ✅ Transform ORM models to Pydantic schemas
- ❌ NO SQL queries directly
- ❌ NO HTTP concerns

### 4. Repository Layer (`app/repositories/`)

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

### 5. Models Layer (`app/models/`)

**Responsibility**: Database schema (SQLAlchemy ORM)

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

## 🔄 Models vs Schemas

It's important to understand the difference between these two concepts:

### SQLAlchemy Models (`app/models/`)
- **Purpose**: Represent database tables
- **Used for**: Database operations (queries, inserts, updates)
- **Type**: ORM (Object-Relational Mapping)
- **Example**: `Oferta`, `Persona`, `Usuario`
- **When**: Internal data persistence

### Pydantic Schemas (`app/schemas/`)
- **Purpose**: Validate API requests/responses
- **Used for**: HTTP input/output validation
- **Type**: Data validation models
- **Example**: `OfertaListResponse`, `OfertaSummary`
- **When**: External API communication

### Conversion Flow
```python
# Database → ORM Model → Pydantic Schema → JSON Response
result = await db.execute(stmt)          # Query database
oferta = result.scalar_one()             # ← SQLAlchemy Model (Oferta)
oferta_schema = OfertaSummary.model_validate(oferta)  # ← Pydantic Schema
return oferta_schema                     # ← Auto-serialized to JSON
```

### Why Both?
1. **Separation of Concerns**: Database structure != API structure
2. **Flexibility**: Can expose different fields in API vs DB
3. **Security**: Hide sensitive DB fields from API responses
4. **Validation**: Pydantic validates incoming/outgoing data
5. **Documentation**: Pydantic schemas generate OpenAPI docs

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

To add a new entity (e.g., `Persona`), follow these steps:

### 1. Create Pydantic Schemas
```python
# app/schemas/persona.py
from pydantic import BaseModel, Field
from typing import Optional

class PersonaBase(BaseModel):
    pk_persona: int
    nombre: Optional[str]
    apellido_paterno: Optional[str]
    telefono: Optional[str]

    model_config = ConfigDict(from_attributes=True)

class PersonaDetailResponse(ResponseBase):
    data: PersonaBase
```

### 2. Create Repository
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

### 3. Create Service
```python
# app/services/persona_service.py
from app.schemas.persona import PersonaBase, PersonaDetailResponse

class PersonaService:
    def __init__(self, db: AsyncSession, rbac_filters: dict):
        self.repository = PersonaRepository(db)
        self.rbac = RBACFilter(rbac_filters)

    async def get_persona(self, id: int) -> PersonaDetailResponse | ErrorResponse:
        persona = await self.repository.get_by_id(id)
        if not persona:
            return ErrorResponse(status="error", message="Persona not found")

        # Transform ORM model to Pydantic schema
        persona_data = PersonaBase.model_validate(persona)

        return PersonaDetailResponse(status="success", data=persona_data)
```

### 4. Create API Route
```python
# app/api/v1/routes/personas.py
from app.schemas.persona import PersonaDetailResponse

@router.get(
    "/personas/{id}",
    response_model=PersonaDetailResponse | ErrorResponse
)
async def get_persona(
    id: int,
    service: PersonaService = Depends(get_persona_service)
) -> PersonaDetailResponse | ErrorResponse:
    return await service.get_persona(id)
```

### 5. Register Route
```python
# app/api/v1/router.py
from app.api.v1.routes import personas

api_router.include_router(
    personas.router,
    tags=["Personas"],
)
```

## 🎯 Best Practices

1. **Keep routes thin**: API routes should only handle HTTP concerns
2. **Use Pydantic schemas**: Always validate input/output with Pydantic
3. **Business logic in services**: All business rules go in service layer
4. **Data access in repositories**: All SQL queries in repository layer
5. **RBAC at service layer**: Security enforcement in services
6. **Transform in services**: Convert SQLAlchemy models to Pydantic schemas in services
7. **Dependency injection**: Use FastAPI's `Depends()` for services
8. **Async all the way**: Use `async/await` throughout the stack
9. **Type hints everywhere**: Use type annotations for better IDE support
10. **response_model on routes**: Always specify `response_model` for automatic validation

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

### After (layered with Pydantic):
```python
# Schema: Validation
class OfertaListResponse(BaseModel):
    status: str
    count: int
    data: list[OfertaSummary]
    filters_applied: RBACFiltersInfo

# Route: HTTP only
@router.get("/ofertas", response_model=OfertaListResponse)
async def get_ofertas(
    service: OfertaService = Depends(...)
) -> OfertaListResponse:
    return await service.get_ofertas()

# Service: Business logic + RBAC + transformation
class OfertaService:
    async def get_ofertas(self) -> OfertaListResponse:
        stmt = self.repository.build_query()
        stmt = self.rbac.apply_filters(stmt)
        ofertas = await self.repository.get_all(stmt)

        # Transform to Pydantic schemas
        ofertas_data = [OfertaSummary.model_validate(o) for o in ofertas]
        rbac_info = RBACFiltersInfo(**self.rbac.get_filter_summary())

        return OfertaListResponse(
            status="success",
            count=len(ofertas_data),
            data=ofertas_data,
            filters_applied=rbac_info
        )

# Repository: Data access only
class OfertaRepository:
    async def get_all(self, stmt) -> list[Oferta]:  # ← Returns ORM models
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
