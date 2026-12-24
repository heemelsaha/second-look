"""Second Look competition toolkit."""


__version__ = "0.14.0rc1"


def __getattr__(name: str) -> object:
    if name == "analyze":
        from .screens.analysis import analyze
        return analyze
    if name == "AdvantageWindow":
        from .screens.advantage import AdvantageWindow
        return AdvantageWindow
    if name == "ExposureAudit":
        from .screens.exposure import ExposureAudit

        return ExposureAudit
    if name == "TimingAudit":
        from .screens.film import TimingAudit

        return TimingAudit
    raise AttributeError(name)
