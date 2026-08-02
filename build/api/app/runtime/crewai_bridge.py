"""
Legacy compatibility wrapper for the pre-rebrand bridge module.

Originally: build/shared/crewai_bridge.py
This was a 7-line shim that re-exported the OLD ``shizoai_bridge`` module.
The runtime port keeps the same role but rebinds the import to the new
package location ``app.runtime.shizoai_bridge``.

New code should import ``app.runtime.shizoai_bridge`` directly. This
module remains only so older integrations do not break during transition.
"""
from app.runtime.shizoai_bridge import *  # noqa: F401,F403
