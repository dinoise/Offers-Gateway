"""
RBAC (Role-Based Access Control) module.

Provides Row-Level Security (RLS) filtering for database queries.
"""

from .rbac_filter import RBACFilter, extract_rbac_filters

__all__ = ['RBACFilter', 'extract_rbac_filters']
