"""Errors for ralph-design scripts."""


class DesignError(Exception):
    def __init__(self, message: str, code: int = 1) -> None:
        super().__init__(message)
        self.code = code
