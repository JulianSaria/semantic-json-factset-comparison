import os
from datetime import timedelta


class BaseConfig:
    """
      Base configuration shared across environments.

      Notes:
      - Values are read from environment variables where appropriate.
      - API keys are expected to be set via env vars (no fallback defaults).
    """
    SECRET_KEY                 = os.environ.get("SECRET_KEY", "change-me-in-prod")
    SESSION_TYPE               = "filesystem"
    SESSION_FILE_DIR           = os.path.join(os.path.dirname(__file__), "flask_session")
    SESSION_FILE_THRESHOLD     = 7
    SESSION_PERMANENT          = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)

    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173")

    # NLP
    SPACY_MODEL = os.environ.get("SPACY_MODEL", "en_core_web_sm")

    #SBERT MODEL
    SBERT_MODEL = os.environ.get("SBERT_MODEL", "all-MiniLM-L6-v2")

    # OpenAI API family: "responses" (client.responses.create) or "completions" (client.chat.completions.create)
    OPENAI_API_FAMILY = os.getenv("OPENAI_API_FAMILY", "responses").lower()

    # GoogleAPI
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

    # OpenAI
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
    OPENAI_DEPLOYMENT_NAMES = ["gpt-4.1-nano", "gpt-4o-mini",  "gpt-5-mini", "gpt-4.1-mini", "o4-mini",
                               "o3-mini", "o1-mini", "gpt-5", "gpt-4.1", "gpt-4o", "o3",  "o1"]

    # AzureOpenAI
    AZURE_ENDPOINT = os.getenv("AZURE_ENDPOINT_URL")
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_API_VERSION = "2025-03-01-preview"
    AZURE_DEPLOYMENT_NAMES = ["Saria-o3-mini", "saria-gpt-4o", "saria-gpt-4.1", "saria-gpt-5-mini", "saria-gpt-5"]

    #ModelCost
    MODEL_PRICING = {
        "gpt-4.1-nano": (0.10, 0.40),
        "gpt-4o-mini": (0.15, 0.60),
        "saria-gpt-5-mini": (0.25, 2.00),
        "gpt-5-mini": (0.25, 2.00),
        "gpt-4.1-mini": (0.40, 1.60),
        "o4-mini": (1.10, 4.40),
        "Saria-o3-mini": (1.10, 4.40),
        "o3-mini": (1.10, 4.40),
        "o1-mini": (1.10, 4.40),
        "saria-gpt-5": (1.25, 10.00),
        "gpt-5": (1.25, 10.00),
        "saria-gpt-4.1": (2.00, 8.00),
        "gpt-4.1": (2.00, 8.00),
        "saria-gpt-4o": (2.50, 10.00),
        "gpt-4o": (2.50, 10.00),
        "o3": (10.00, 40.00),
        "o1": (15.00, 60.00)
    }

    REASONING_MODELS = [
        "o4-mini",
        "saria-gpt-5-mini",
        "gpt-5-mini",
        "o3-mini",
        "Saria-o3-mini",
        "o1-mini",
        "saria-gpt-5",
        "gpt-5",
        "o3",
        "o1"
    ]

    # DEBUG
    # Saves comparison pipeline response in output directory
    EXPORT_COMPARE_OUTPUT = os.getenv("EXPORT_COMPARE_OUTPUT", "0") == "1"
    # Saves prompt logs for each key in logs directory
    LOG_PROMPTS = os.getenv("LOG_PROMPTS", "0") == "1"



class DevelopmentConfig(BaseConfig):
    DEBUG = True


class ProductionConfig(BaseConfig):
    DEBUG = False
