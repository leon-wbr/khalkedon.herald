import logging
import time
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from herald.db import db
from herald.blueprints.core import bp as core_bp

_START_TIME: float | None = None


def create_app(config: dict | None = None) -> Flask:
    global _START_TIME
    _START_TIME = time.monotonic()

    load_dotenv()

    app = Flask(__name__)

    data_dir = Path(app.root_path).parent.parent / "data"
    data_dir.mkdir(exist_ok=True)

    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{data_dir / 'herald.db'}"
    if config:
        app.config.update(config)

    db.init_app(app)
    app.register_blueprint(core_bp)

    with app.app_context():
        db.create_all()

    compose_logger = logging.getLogger("herald.compose")
    compose_logger.setLevel(logging.DEBUG)
    compose_logger.addHandler(logging.StreamHandler())


    return app


def uptime_seconds() -> float:
    if _START_TIME is None:
        return 0.0
    return time.monotonic() - _START_TIME
