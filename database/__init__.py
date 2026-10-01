"""
Database package for PostgreSQL / Supabase connection and state persistence.
"""
from .db import (
    ProductModel,
    VideoScriptModel,
    AffiliateCreatorModel,
    PendingApprovalModel,
    DatabaseManager,
    db_manager,
)

__all__ = [
    "ProductModel",
    "VideoScriptModel",
    "AffiliateCreatorModel",
    "PendingApprovalModel",
    "DatabaseManager",
    "db_manager",
]
