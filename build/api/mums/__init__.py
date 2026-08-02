"""
mums/__init__.py — Native MuM's (Multiple-unified-Master'Swarm) module for shizoai-react.

This package is the *native* integration of the MuM's admin plane into
shizoai-react. The 27/321/963 swarm is validated, kicked off, and managed
through the SAME shizoai-mcp server that hosts the other 70+ tools — no
extra container, no extra DB.
"""
from mums.roster_validator import RosterValidator, InvariantResult  # noqa: F401

__all__ = ["RosterValidator", "InvariantResult"]