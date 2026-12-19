"""Deterministic rule-based statutory resolver for IPC <-> BNS and CrPC <-> BNSS."""

from src.statutory_resolver.resolver import (
    DEFAULT_MAPPING_PATH,
    StatutoryMappingError,
    StatutoryResolver,
    resolve_statutes,
)
from src.statutory_resolver.schemas import (
    MappingEntry,
    MappingTableFile,
    ResolvedMapping,
    StatutoryResolverResult,
    UnexpandedRange,
)

__all__ = [
    "DEFAULT_MAPPING_PATH",
    "MappingEntry",
    "MappingTableFile",
    "ResolvedMapping",
    "StatutoryMappingError",
    "StatutoryResolver",
    "StatutoryResolverResult",
    "UnexpandedRange",
    "resolve_statutes",
]
