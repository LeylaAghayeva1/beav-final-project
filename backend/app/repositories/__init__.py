"""Repositories: the ONLY place that writes SQL queries.

Each function does one database job ("find a user by username", "count taken spots").
No business rules and no HTTP here, so services stay short and readable, and if the
database changes only this folder changes.
"""
