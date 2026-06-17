from flask import Flask
from flask_cors import CORS


def create_app() -> Flask:
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config["JSON_AS_ASCII"] = False
    CORS(app)

    from .routes import bp
    app.register_blueprint(bp)
    return app
