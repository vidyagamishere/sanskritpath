"""Consistent API errors."""

from __future__ import annotations


class AppError(Exception):
    def __init__(self, detail: str, code: str, status_code: int = 400):
        super().__init__(detail)
        self.detail = detail
        self.code = code
        self.status_code = status_code


class ContentError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors
