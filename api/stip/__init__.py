"""Stip backend as a mountable package.

    import stip
    app.include_router(stip.router)          # every route is under /stip
    stip.startup(); stip.shutdown()          # from the host's lifespan
    stip.jobs.run_retention()                # from the host's cron job

See api/README.md.
"""

from . import jobs
from .router import router, shutdown, startup

__all__ = ["jobs", "router", "startup", "shutdown"]
