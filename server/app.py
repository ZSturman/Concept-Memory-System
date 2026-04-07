"""Flask + SocketIO application setup."""

import os
from flask import Flask
from flask_socketio import SocketIO

socketio = SocketIO(cors_allowed_origins="*", async_mode="eventlet")


def create_app() -> Flask:
    app = Flask(
        __name__,
        static_folder=os.path.join(os.path.dirname(__file__), "static"),
        static_url_path="/static",
    )
    app.config["SECRET_KEY"] = "concept-memory-dev"

    from server.api import api_bp, register_socketio_events
    app.register_blueprint(api_bp)
    register_socketio_events(socketio)

    @app.route("/")
    def index():
        return app.send_static_file("index.html")

    socketio.init_app(app)
    return app
