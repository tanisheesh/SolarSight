"""Errors with a message that is safe to show to a user."""


class SolarSightError(Exception):
    """Base class. The text never holds a key, a path or a stack trace."""


class InvalidInputError(SolarSightError):
    """The area or the year cannot be analysed."""


class NoBuildingsError(SolarSightError):
    """No building footprint was found in the area."""


class SourceError(SolarSightError):
    """A data source did not answer or sent something unusable."""

    def __init__(self, source: str, reason: str) -> None:
        super().__init__(f"{source}: {reason}")
        self.source = source
