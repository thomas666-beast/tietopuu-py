from .core import loads, dumps, TietopuuError

MEDIA_TYPE = "application/vnd.tietopuu"
VERSION = 1
__all__ = ["loads", "dumps", "TietopuuError", "MEDIA_TYPE", "VERSION"]
