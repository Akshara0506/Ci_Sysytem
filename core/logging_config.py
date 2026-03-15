"""
🔍 Centralized Logging Configuration
"""
import logging
import sys
from datetime import datetime

# Configure root logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('ci_system.log', mode='a', encoding='utf-8')
    ]
)

def get_logger(name):
    """Get a configured logger instance."""
    return logging.getLogger(name)

# Module-level loggers
logger_api = get_logger("API")
logger_db = get_logger("DATABASE")
logger_nlp = get_logger("NLP")
logger_scraper = get_logger("SCRAPER")
logger_ai = get_logger("AI_ENGINE")
logger_cache = get_logger("CACHE")
