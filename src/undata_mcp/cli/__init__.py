"""Command-line interface for UNdata.

Thin adapter over ``services/`` — every command builds a client, calls a
service function, and renders the result. No business logic lives here.
"""
