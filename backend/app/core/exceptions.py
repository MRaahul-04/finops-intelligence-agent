class FinOpsError(Exception):
    """Base application exception."""


class NotFoundError(FinOpsError):
    """Raised when an entity cannot be found."""


class QueueUnavailableError(FinOpsError):
    """Raised when queue mode is requested but not available."""


class UnauthorizedError(FinOpsError):
    """Raised when API key validation fails."""
