"""Re-export role↔pack mapping for callers that import this module."""

from app.services.model_catalog import PACK_TO_ROLE, ROLE_TO_PACK, SHARED_PACKS, packs_for_role

__all__ = ["PACK_TO_ROLE", "ROLE_TO_PACK", "SHARED_PACKS", "packs_for_role"]
