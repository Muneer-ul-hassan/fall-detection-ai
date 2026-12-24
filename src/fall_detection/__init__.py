"""Fall detection package."""
from .config import Settings, load_settings
from .state import FallState, FallStateMachine, torso_angle

__all__ = ["Settings", "load_settings", "FallState", "FallStateMachine", "torso_angle"]
__version__ = "0.1.0"
