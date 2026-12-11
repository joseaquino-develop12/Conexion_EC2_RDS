from flask import Flask
from app.config import Config
from app.database import init_db
from app.routes.main_routes import main_bp
from app.routes.dish_routes import dish_bp
from app.routes.contact_routes import contact_bp


def create_app(config_class=Config):
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

    init_db(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(dish_bp)
    app.register_blueprint(contact_bp)

    return app