"""Coordinate redirect cache reads and fills across concurrent callers.

Redis leases coordinate processes. Local locks protect only threads in
the same process, and neither mechanism replaces database constraints.
"""
