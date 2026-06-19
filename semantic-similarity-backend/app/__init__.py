from flask import Flask
from flask_session import Session
from flask_cors import CORS

from openai import OpenAI, AsyncOpenAI
from openai import AzureOpenAI, AsyncAzureOpenAI

from app.comparison_pipeline.entity_conversion.normalizer import Normalizer
from app.comparison_pipeline.entity_conversion.entity_factory import EntityFactory
from app.comparison_pipeline.analysis.chatgpt.chatgpt_client import ChatGPTClient
from app.config import DevelopmentConfig

from app.routes.compare import compare_bp
from app.routes.inspect import inspect_bp
from app.routes.upload import upload_bp
from app.routes.compare_full import compare_full_bp
from app.routes.compare_swagger import compare_swagger_bp

def create_app(config_object=DevelopmentConfig):
    """
    Create and configure the Flask application instance.

    Parameters:
    config_object (object): Config object/class loaded via `app.config.from_object(...)`.

    Returns:
    Flask: Configured Flask application.

    Notes:
    - Initializes Session + CORS.
    - Stores runtime services in `app.extensions` (e.g., entity_factory, chatgpt_client).
    - Registers all API blueprints under `/api`.
    """
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config["JSON_SORT_KEYS"] = False

    Session(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}}, supports_credentials=True)

    # ——— initialize spaCy/EntityFactory ———
    normalizer = Normalizer(model_name=app.config["SPACY_MODEL"])
    entity_factory = EntityFactory(normalizer)
    app.extensions["entity_factory"] = entity_factory

    # ——— initialize OpenAI/Azure clients ———
    openai_sync = OpenAI(api_key=app.config["OPENAI_API_KEY"])
    openai_async = AsyncOpenAI(api_key=app.config["OPENAI_API_KEY"])

    azure_sync = AzureOpenAI(
        azure_endpoint=app.config["AZURE_ENDPOINT"],
        api_key=app.config["AZURE_OPENAI_API_KEY"],
        api_version=app.config["AZURE_API_VERSION"],
    )
    azure_async = AsyncAzureOpenAI(
        azure_endpoint=app.config["AZURE_ENDPOINT"],
        api_key=app.config["AZURE_OPENAI_API_KEY"],
        api_version=app.config["AZURE_API_VERSION"],
    )

    chatgpt_client = ChatGPTClient(
        openai_sync=openai_sync,
        openai_async=openai_async,
        azure_sync=azure_sync,
        azure_async=azure_async,
        azure_models=app.config["AZURE_DEPLOYMENT_NAMES"],
        openai_models=app.config["OPENAI_DEPLOYMENT_NAMES"]
    )

    app.extensions["chatgpt_client"] = chatgpt_client

    # Register API blueprints
    app.register_blueprint(upload_bp,  url_prefix='/api')
    app.register_blueprint(inspect_bp, url_prefix='/api')
    app.register_blueprint(compare_bp, url_prefix='/api')
    app.register_blueprint(compare_full_bp, url_prefix='/api')
    app.register_blueprint(compare_swagger_bp, url_prefix='/api')

    return app


