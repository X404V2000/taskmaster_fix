"""task_tracker -- a tiny JSON-backed task tracker (Week 1 learning project)."""

from .models import VALID_PRIORITIES, Task
from .store import TaskStore

__all__ = ["Task", "TaskStore", "VALID_PRIORITIES"]
__version__ = "0.1.0"
