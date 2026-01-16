"""
RBAC Settings using Pydantic.

Replaces agent_config.json with type-safe Pydantic Settings.
Can be overridden via environment variables or .env file.
"""

from typing import Dict, List, Literal
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.logging import get_logger

logger = get_logger(__name__)


# ==================== Sub-models ====================

class RoleDetail(BaseModel):
    """Details for a specific role."""
    name: str = Field(description="Role display name")
    status: int = Field(description="Role status (0=inactive, 1=active)")
    level: int = Field(ge=1, le=9, description="Hierarchy level (1=highest, 9=lowest)")


class HierarchyLevel(BaseModel):
    """Configuration for a hierarchy level."""
    name: str = Field(description="Level name")
    access_level: str = Field(description="Access level type")
    data_scope: str = Field(description="Data scope for this level")
    authority_level: int = Field(ge=1, le=9, description="Authority level")
    roles: List[int] = Field(default_factory=list, description="Role IDs in this level")


class AICapabilities(BaseModel):
    """AI capabilities for a hierarchy level range."""
    type: str = Field(description="Agent type")
    capabilities: List[str] = Field(default_factory=list, description="Allowed capabilities")
    data_access: List[str] = Field(default_factory=list, description="Data access permissions")
    restrictions: List[str] = Field(default_factory=list, description="Access restrictions")


class GeographicScope(BaseModel):
    """Geographic scope filtering by hierarchy levels."""
    national: List[int] = Field(default_factory=lambda: [1, 2])
    divisional: List[int] = Field(default_factory=lambda: [3])
    regional: List[int] = Field(default_factory=lambda: [4])
    multi_branch: List[int] = Field(default_factory=lambda: [5, 6])
    single_branch: List[int] = Field(default_factory=lambda: [7, 8, 9])


class InformationSensitivity(BaseModel):
    """Information sensitivity access by hierarchy levels."""
    strategic_financial: List[int] = Field(default_factory=lambda: [1, 2])
    operational_financial: List[int] = Field(default_factory=lambda: [1, 2, 3])
    performance_metrics: List[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 6])
    client_data: List[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 6, 7, 8])
    personal_data: List[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 6, 7, 8, 9])


class FunctionalAreas(BaseModel):
    """Functional area access by role IDs."""
    risk_management: List[int] = Field(default_factory=lambda: [1, 2, 47, 46, 49])
    commercial: List[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 12, 13, 28, 30])
    operations: List[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 6, 8, 48])
    client_service: List[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 11, 43])
    analytics: List[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 22, 25, 26, 27, 52])


class DataFilteringRules(BaseModel):
    """Data filtering rules configuration."""
    geographic_scope: GeographicScope = Field(default_factory=GeographicScope)
    information_sensitivity: InformationSensitivity = Field(default_factory=InformationSensitivity)
    functional_areas: FunctionalAreas = Field(default_factory=FunctionalAreas)


class QueryRestrictions(BaseModel):
    """Query restrictions for a level range."""
    allowed_queries: List[str] = Field(default_factory=list)
    forbidden_queries: List[str] = Field(default_factory=list)


class EscalationRule(BaseModel):
    """Escalation rule for data request denial."""
    level_8_9: str = Field(default="supervisor_approval_required")
    level_5_6_7: str = Field(default="manager_approval_required")
    level_3_4: str = Field(default="director_approval_required")
    level_1_2: str = Field(default="no_escalation_needed")


class DataScopeMapping(BaseModel):
    """Mapping from hierarchy level to data scope."""
    level_to_scope: Dict[int, str] = Field(
        default_factory=lambda: {
            1: "national",           # Alta Dirección
            2: "national_by_area",   # Gerencia Nacional
            3: "multi_regional",     # Divisional
            4: "single_region",      # Regional
            5: "multi_branch",       # Supervisión
            6: "operational",        # Admin Operativa
            7: "functional_area",    # Análisis
            8: "personal_clients",   # Operaciones Front-End
            9: "limited_functional", # Soporte
        },
        description="Hierarchy level to data scope mapping"
    )
    default_scope: str = Field(
        default="personal_clients",
        description="Default scope when level not found"
    )


class GeographicScopeMapping(BaseModel):
    """Mapping from hierarchy levels to geographic scopes."""
    national: List[int] = Field(
        default_factory=lambda: [1, 2],
        description="Levels with national scope"
    )
    divisional: List[int] = Field(
        default_factory=lambda: [3],
        description="Levels with divisional scope"
    )
    regional: List[int] = Field(
        default_factory=lambda: [4],
        description="Levels with regional scope"
    )
    multi_branch: List[int] = Field(
        default_factory=lambda: [5, 6],
        description="Levels with multi-branch scope"
    )
    single_branch: List[int] = Field(
        default_factory=lambda: [7, 8, 9],
        description="Levels with single-branch scope"
    )

    def get_scope_for_level(self, level: int) -> str:
        """Get geographic scope for a hierarchy level."""
        if level in self.national:
            return "national"
        elif level in self.divisional:
            return "divisional"
        elif level in self.regional:
            return "regional"
        elif level in self.multi_branch:
            return "multi_branch"
        else:
            return "single_branch"


class ResourceAccessMatrix(BaseModel):
    """Access control matrix for different resource types."""
    ofertas: List[int] = Field(
        default_factory=lambda: [1, 2, 3, 4, 5, 6, 7, 8],
        description="Levels allowed to access ofertas"
    )
    personas: List[int] = Field(
        default_factory=lambda: [1, 2, 3, 4, 5, 6, 7, 8],
        description="Levels allowed to access personas"
    )
    financial_data: List[int] = Field(
        default_factory=lambda: [1, 2, 3],
        description="Levels allowed to access financial data"
    )
    sensitive_metrics: List[int] = Field(
        default_factory=lambda: [1, 2, 3, 4, 5],
        description="Levels allowed to access sensitive metrics"
    )
    analytical_tools: List[int] = Field(
        default_factory=lambda: [1, 2, 3, 4, 5, 6, 7],
        description="Levels allowed to access analytical tools"
    )
    default_access: List[int] = Field(
        default_factory=lambda: [1, 2, 3, 4, 5, 6, 7, 8, 9],
        description="Default access levels for unspecified resources"
    )

    def get_allowed_levels(self, resource_type: str) -> List[int]:
        """Get allowed hierarchy levels for a resource type."""
        return getattr(self, resource_type, self.default_access)


class NivelGeograficoMapping(BaseModel):
    """
    Mapping de niveles geográficos de la base de datos a hierarchy levels.

    HYBRID APPROACH:
    - PREFERRED: Use nivel.orden from DB (dynamic, via convert_orden_to_hierarchy)
    - FALLBACK: Use nivel_to_hierarchy mapping (for dev environment without orden)

    Production uses nivel.orden (1-6) which maps to hierarchy_level:
        orden=6 (DIRECCION)        → hierarchy_level=1
        orden=5 (GERENCIA NACIONAL)→ hierarchy_level=2
        orden=4 (DIVISION)         → hierarchy_level=3
        orden=3 (REGION)           → hierarchy_level=4
        orden=2 (SUPERVISION)      → hierarchy_level=5
        orden=1 (ASESORIA)         → hierarchy_level=8
    """

    # FALLBACK mapping for dev environment (when nivel.orden is not reliable)
    # In production, nivel.orden is used dynamically instead
    nivel_to_hierarchy: Dict[int, int] = Field(
        default_factory=lambda: {
            # Development environment mappings (fk_nivel → hierarchy_level)
            # These are only used when nivel.orden is None or unreliable
            6: 1,   # DIRECCIÓN
            5: 2,   # GERENCIA NACIONAL
            4: 3,   # DIVISIÓN
            3: 4,   # REGIÓN
            2: 5,   # SUPERVISIÓN
            1: 8,   # ASESORÍA
        },
        description="FALLBACK: Mapping de fk_nivel a hierarchy_level (used when orden unavailable)"
    )

    hierarchy_to_name: Dict[int, str] = Field(
        default_factory=lambda: {
            1: "DIRECCIÓN",
            2: "GERENCIA NACIONAL",
            3: "DIVISIÓN",
            4: "REGIÓN",
            5: "SUPERVISIÓN",
            6: "COORDINACIÓN",
            7: "ANÁLISIS ESPECIALIZADO",
            8: "ASESORÍA / OPERACIONES",
            9: "SOPORTE (sin asignación)",
        },
        description="Nombres descriptivos de hierarchy levels"
    )

    default_level: int = Field(
        default=9,
        ge=1,
        le=9,
        description="Hierarchy level por defecto cuando nivel no está mapeado"
    )


# ==================== Main Settings Class ====================

class RBACSettings(BaseSettings):
    """
    RBAC Configuration Settings.

    Replaces agent_config.json with Pydantic Settings.
    All fields can be overridden via environment variables with RBAC_ prefix.
    """

    model_config = SettingsConfigDict(
        env_prefix="RBAC_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="allow",
    )

    # ==================== Metadata ====================

    version: str = Field(
        default="1.0",
        description="Configuration version"
    )

    description: str = Field(
        default="Configuración de jerarquía de roles para Agente IA Maxikash",
        description="Configuration description"
    )

    # ==================== Role Details ====================

    role_details: Dict[str, RoleDetail] = Field(
        default_factory=lambda: {
            "1": RoleDetail(name="Gerente Mesa Control", status=0, level=2),
            "4": RoleDetail(name="PROMOTOR", status=1, level=8),
            "5": RoleDetail(name="ANALISTA", status=1, level=7),
            "6": RoleDetail(name="TESORERIA", status=1, level=9),
            "8": RoleDetail(name="GERENTE MESA CONTROL", status=1, level=2),
            "10": RoleDetail(name="ADMINISTRADOR", status=1, level=1),
            "11": RoleDetail(name="ATC", status=1, level=8),
            "12": RoleDetail(name="SUPERVISOR COMERCIAL", status=1, level=5),
            "13": RoleDetail(name="ADMIN COMERCIAL", status=1, level=6),
            "15": RoleDetail(name="REGIONAL", status=1, level=4),
            "20": RoleDetail(name="SUPERVISOR EXTERNO", status=1, level=5),
            "21": RoleDetail(name="REGIONAL WALDOS", status=1, level=4),
            "22": RoleDetail(name="ANALISTA DE CARTERA", status=1, level=7),
            "23": RoleDetail(name="SUPERVISOR ECOMMERCE", status=1, level=5),
            "24": RoleDetail(name="PROMOTOR ECOMMERCE", status=1, level=8),
            "25": RoleDetail(name="ANALISTA DE CARTERA V2", status=1, level=7),
            "26": RoleDetail(name="DATA", status=1, level=7),
            "27": RoleDetail(name="analista dispersión", status=1, level=7),
            "28": RoleDetail(name="ANALISTA DE COMERCIAL", status=1, level=7),
            "29": RoleDetail(name="PROMOTOR SOL-API", status=1, level=8),
            "30": RoleDetail(name="ADMINISTRACION COMERCIAL", status=1, level=6),
            "32": RoleDetail(name="DIRECTOR", status=1, level=1),
            "34": RoleDetail(name="DIRECCION", status=1, level=1),
            "35": RoleDetail(name="DIVISIONAL", status=0, level=3),
            "39": RoleDetail(name="DIRECCION", status=1, level=1),
            "41": RoleDetail(name="REGION", status=1, level=4),
            "43": RoleDetail(name="ASESORIA", status=1, level=8),
            "44": RoleDetail(name="GERENTE NACIONAL", status=1, level=2),
            "46": RoleDetail(name="Analista Riesgo", status=1, level=7),
            "47": RoleDetail(name="GERENTE RIESGO", status=1, level=2),
            "48": RoleDetail(name="SUPERVISOR MESA DE CONTROL", status=1, level=5),
            "49": RoleDetail(name="ANALISTA DE RIESGO2", status=1, level=7),
            "52": RoleDetail(name="ANALISTA DE PREVENCION", status=1, level=7),
            "53": RoleDetail(name="SUPERVISOR ECOMMERCE/EXTERNO", status=1, level=5),
            "54": RoleDetail(name="Division", status=1, level=3),
            "55": RoleDetail(name="Supervision", status=1, level=5),
            "57": RoleDetail(name="Supervisor CKlass", status=1, level=5),
        },
        description="Role details mapping role_id -> RoleDetail"
    )

    # ==================== Hierarchy Levels ====================

    hierarchy_levels: Dict[str, HierarchyLevel] = Field(
        default_factory=lambda: {
            "1": HierarchyLevel(
                name="Alta Dirección",
                access_level="strategic",
                data_scope="national",
                authority_level=1,
                roles=[10, 32, 39, 34]
            ),
            "2": HierarchyLevel(
                name="Gerencia Nacional",
                access_level="executive",
                data_scope="national_by_area",
                authority_level=2,
                roles=[8, 44, 47]
            ),
            "3": HierarchyLevel(
                name="Gestión Divisional",
                access_level="divisional",
                data_scope="multi_regional",
                authority_level=3,
                roles=[54, 35]
            ),
            "4": HierarchyLevel(
                name="Gestión Regional",
                access_level="regional",
                data_scope="single_region",
                authority_level=4,
                roles=[15, 21, 41]
            ),
            "5": HierarchyLevel(
                name="Supervisión",
                access_level="supervisory",
                data_scope="multi_branch",
                authority_level=5,
                roles=[55, 12, 20, 48, 57, 23, 53]
            ),
            "6": HierarchyLevel(
                name="Administración Operativa",
                access_level="administrative",
                data_scope="operational",
                authority_level=6,
                roles=[13, 30]
            ),
            "7": HierarchyLevel(
                name="Análisis Especializado",
                access_level="analytical",
                data_scope="functional_area",
                authority_level=7,
                roles=[5, 22, 25, 46, 49, 28, 52, 26, 27]
            ),
            "8": HierarchyLevel(
                name="Operaciones Front-End",
                access_level="operational",
                data_scope="personal_clients",
                authority_level=8,
                roles=[4, 24, 29, 11, 43]
            ),
            "9": HierarchyLevel(
                name="Soporte Operativo",
                access_level="support",
                data_scope="limited_functional",
                authority_level=9,
                roles=[6]
            ),
        },
        description="Hierarchy level configuration"
    )

    # ==================== AI Capabilities ====================

    ai_capabilities_by_level: Dict[str, AICapabilities] = Field(
        default_factory=lambda: {
            "1-2": AICapabilities(
                type="strategic_agent",
                capabilities=[
                    "predictive_analytics",
                    "executive_reporting",
                    "risk_analysis",
                    "performance_monitoring",
                    "strategic_insights",
                    "national_comparisons"
                ],
                data_access=[
                    "all_branches",
                    "all_regions",
                    "financial_data",
                    "strategic_metrics",
                    "comparative_analysis"
                ],
                restrictions=[]
            ),
            "3-4": AICapabilities(
                type="regional_agent",
                capabilities=[
                    "regional_performance",
                    "divisional_metrics",
                    "branch_comparison",
                    "operational_insights"
                ],
                data_access=[
                    "assigned_region",
                    "regional_branches",
                    "regional_metrics",
                    "team_performance"
                ],
                restrictions=[
                    "no_other_regions",
                    "no_strategic_financial_data"
                ]
            ),
            "5-6": AICapabilities(
                type="supervisory_agent",
                capabilities=[
                    "team_performance",
                    "operational_metrics",
                    "alert_management",
                    "process_monitoring"
                ],
                data_access=[
                    "supervised_branches",
                    "team_metrics",
                    "operational_data"
                ],
                restrictions=[
                    "own_supervision_area_only",
                    "no_financial_details",
                    "no_strategic_data"
                ]
            ),
            "7": AICapabilities(
                type="analytical_agent",
                capabilities=[
                    "specialized_analysis",
                    "report_generation",
                    "data_visualization",
                    "trend_analysis"
                ],
                data_access=[
                    "functional_area_data",
                    "analytical_datasets",
                    "specialized_metrics"
                ],
                restrictions=[
                    "area_specific_only",
                    "no_cross_functional_data",
                    "limited_historical_data"
                ]
            ),
            "8-9": AICapabilities(
                type="operational_agent",
                capabilities=[
                    "client_information",
                    "basic_reporting",
                    "status_updates",
                    "task_management"
                ],
                data_access=[
                    "own_clients_only",
                    "personal_metrics",
                    "assigned_tasks"
                ],
                restrictions=[
                    "personal_scope_only",
                    "no_sensitive_data",
                    "no_analytical_tools",
                    "basic_queries_only"
                ]
            ),
        },
        description="AI capabilities by hierarchy level ranges"
    )

    # ==================== Data Filtering Rules ====================

    data_filtering_rules: DataFilteringRules = Field(
        default_factory=DataFilteringRules,
        description="Data filtering rules configuration"
    )

    # ==================== Query Restrictions ====================

    query_restrictions: Dict[str, QueryRestrictions] = Field(
        default_factory=lambda: {
            "level_1_2": QueryRestrictions(
                allowed_queries=["all"],
                forbidden_queries=[]
            ),
            "level_3_4": QueryRestrictions(
                allowed_queries=[
                    "regional_performance",
                    "branch_comparison",
                    "team_metrics",
                    "operational_reports"
                ],
                forbidden_queries=[
                    "other_regions_data",
                    "strategic_financial",
                    "competitor_analysis"
                ]
            ),
            "level_5_6_7": QueryRestrictions(
                allowed_queries=[
                    "area_specific_data",
                    "supervised_teams",
                    "functional_metrics"
                ],
                forbidden_queries=[
                    "cross_area_data",
                    "strategic_information",
                    "sensitive_financial"
                ]
            ),
            "level_8_9": QueryRestrictions(
                allowed_queries=[
                    "own_clients",
                    "personal_metrics",
                    "basic_information"
                ],
                forbidden_queries=[
                    "other_users_data",
                    "sensitive_information",
                    "analytical_data",
                    "strategic_metrics"
                ]
            ),
        },
        description="Query restrictions by level ranges"
    )

    # ==================== Escalation Matrix ====================

    escalation_matrix: Dict[str, EscalationRule] = Field(
        default_factory=lambda: {
            "data_request_denied": EscalationRule()
        },
        description="Escalation rules for denied requests"
    )

    # ==================== Access Control Mappings ====================

    data_scope_mapping: DataScopeMapping = Field(
        default_factory=DataScopeMapping,
        description="Hierarchy level to data scope mapping"
    )

    geographic_scope_mapping: GeographicScopeMapping = Field(
        default_factory=GeographicScopeMapping,
        description="Hierarchy level to geographic scope mapping"
    )

    resource_access_matrix: ResourceAccessMatrix = Field(
        default_factory=ResourceAccessMatrix,
        description="Resource access control matrix"
    )

    nivel_geografico_mapping: NivelGeograficoMapping = Field(
        default_factory=NivelGeograficoMapping,
        description="Mapping de niveles geográficos (tabla nivel) a hierarchy levels"
    )


# ==================== Singleton Instance ====================

_rbac_settings_instance: RBACSettings | None = None


def get_rbac_settings() -> RBACSettings:
    """
    Get global RBACSettings instance (singleton pattern).

    Returns:
        Shared RBACSettings instance
    """
    global _rbac_settings_instance
    if _rbac_settings_instance is None:
        _rbac_settings_instance = RBACSettings()
        logger.info("RBACSettings initialized from Pydantic Settings")
    return _rbac_settings_instance
