"""Claude Code Toolkit: 5 modul praktis untuk simulasi & pelatihan.

Modul:
- OmniRoute: router CLI/web + type_something
- SuperPowers: aktifkan power (speed/strength/wisdom)
- Caveman: simulasi prasejarah + kalkulasi sederhana
- ClaudeCodeSetup: konfigurasi & cek environment
- ClaudeSecurity: sanitasi input, cek path traversal, deteksi secret
"""

from .omniroute import OmniRoute
from .superpowers import SuperPowers
from .caveman import Caveman
from .claude_code_setup import ClaudeCodeSetup
from .claude_security import ClaudeSecurity

__all__ = [
    "OmniRoute",
    "SuperPowers",
    "Caveman",
    "ClaudeCodeSetup",
    "ClaudeSecurity",
]