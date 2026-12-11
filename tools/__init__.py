"""Project tools and compatibility access to the pinned ICT 2.0 tools."""
from ict2_source import SOURCE, matches_revision


_ict2_tools = SOURCE / "tools"
if _ict2_tools.is_dir() and matches_revision():
    __path__.append(str(_ict2_tools))
