"""Shared core logic.

These are plain async functions that take a ``UNdataClient`` and return dicts.
Both the MCP tools (``tools/``) and the CLI (``cli/``) are thin adapters over
this layer — no business logic is duplicated between the two interfaces.
"""
