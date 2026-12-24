from fastapi import FastAPI

from . import __version__, db, middleware
from .config import Settings, get_settings
from .errors import register_error_handlers
from .routes import system, v1


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    middleware.setup_logging(settings.log_level)
    db.init_db(settings.database_path)

    app = FastAPI(
        title="Event RSVP Service",
        version=__version__,
        description="Publish events, join them, and manage capacity with a waiting list. "
                    "Authenticate with the X-API-Key header (get a key from POST /v1/users).",
    )
    app.state.connect = lambda: db.connect(settings.database_path)
    register_error_handlers(app)
    middleware.install(app, settings)
    app.include_router(system)
    app.include_router(v1)
    return app


app = create_app()
