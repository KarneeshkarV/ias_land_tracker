"""State configs for portals whose documented public lookup path omits a captcha step.

Re-verify each portal before automation — government sites add captchas/OTP often.
"""

from .goa import GA
from .himachal_pradesh import HP
from .jharkhand import JH
from .uttarakhand import UK

__all__ = ("UK", "HP", "GA", "JH")
