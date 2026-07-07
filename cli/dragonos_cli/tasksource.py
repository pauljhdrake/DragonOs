"""Single entry point for task reads/writes.

Returns the Zoho ToDo backend when the app is authorised for tasks (the source of
truth, shared with mobile), else the local TaskManager. Both expose the same
methods, so callers -- CLI, TUI, briefing -- don't care which is active.
"""

from __future__ import annotations

from .config import META_DIR
from .tasks import TaskManager


def get_backend():
    """Zoho tasks backend if configured, otherwise the local file backend."""
    from .zoho.config import tasks_configured

    if tasks_configured():
        from .zoho.config import ZohoConfig
        from .zoho.tasks import ZohoTasksProvider

        return ZohoTasksProvider(ZohoConfig.load())
    return TaskManager(META_DIR)


def backend_name() -> str:
    from .zoho.config import tasks_configured

    return "Zoho ToDo" if tasks_configured() else "local"
