"""
⚙️ Application Configuration Management
Centralized settings with environment variable support and validation
"""

import os
from typing import Optional
from enum import Enum


class Environment(str, Enum):
    """Application environments"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings:
    """Application configuration settings"""
    
    # ─── Environment ───
    ENV: str = os.getenv("ENV", Environment.DEVELOPMENT.value)
    DEBUG: bool = ENV == Environment.DEVELOPMENT.value
    
    # ─── API Configuration ───
    API_TITLE: str = "Competitive Intelligence API"
    API_DESCRIPTION: str = "AI-powered market intelligence for e-commerce sellers"
    API_VERSION: str = "3.0.0"
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", 8000))
    API_RELOAD: bool = DEBUG
    
    # ─── Database Configuration ───
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///ci_database.db")
    SQL_ECHO: bool = os.getenv("SQL_ECHO", "false").lower() == "true"
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", 10))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", 20))
    DB_POOL_RECYCLE: int = int(os.getenv("DB_POOL_RECYCLE", 3600))
    
    # ─── Cache Configuration ───
    CACHE_ENABLED: bool = os.getenv("CACHE_ENABLED", "true").lower() == "true"
    CACHE_TTL_DASHBOARD: int = int(os.getenv("CACHE_TTL_DASHBOARD", 1800))  # 30 min
    CACHE_TTL_INTELLIGENCE: int = int(os.getenv("CACHE_TTL_INTELLIGENCE", 3600))  # 1 hour
    CACHE_TTL_PREDICTION: int = int(os.getenv("CACHE_TTL_PREDICTION", 3600))  # 1 hour
    CACHE_MAX_SIZE: int = int(os.getenv("CACHE_MAX_SIZE", 1000))
    
    # ─── Scraper Configuration ───
    SCRAPER_USE_SELENIUM: bool = os.getenv("SCRAPER_USE_SELENIUM", "true").lower() == "true"
    SCRAPER_TIMEOUT: int = int(os.getenv("SCRAPER_TIMEOUT", 30))  # seconds
    SCRAPER_MAX_RETRIES: int = int(os.getenv("SCRAPER_MAX_RETRIES", 3))
    SCRAPER_RETRY_DELAY: int = int(os.getenv("SCRAPER_RETRY_DELAY", 5))  # seconds
    SCRAPER_RATE_LIMIT_MIN: float = float(os.getenv("SCRAPER_RATE_LIMIT_MIN", 1.5))
    SCRAPER_RATE_LIMIT_MAX: float = float(os.getenv("SCRAPER_RATE_LIMIT_MAX", 3.5))
    
    # ─── NLP Configuration ───
    NLP_MODEL_NAME: str = os.getenv("NLP_MODEL_NAME", "en_core_web_sm")
    NLP_BATCH_SIZE: int = int(os.getenv("NLP_BATCH_SIZE", 32))
    
    # ─── Monitoring Configuration ───
    MONITOR_DEFAULT_INTERVAL: int = int(os.getenv("MONITOR_DEFAULT_INTERVAL", 30))  # minutes
    MONITOR_MAX_INTERVAL: int = int(os.getenv("MONITOR_MAX_INTERVAL", 1440))  # 24 hours
    MONITOR_MIN_INTERVAL: int = int(os.getenv("MONITOR_MIN_INTERVAL", 5))  # 5 minutes
    
    # ─── Notification Configuration ───
    NOTIFICATION_CLEANUP_ENABLED: bool = os.getenv("NOTIFICATION_CLEANUP_ENABLED", "true").lower() == "true"
    NOTIFICATION_RETENTION_DAYS: int = int(os.getenv("NOTIFICATION_RETENTION_DAYS", 30))
    NOTIFICATION_BATCH_SIZE: int = int(os.getenv("NOTIFICATION_BATCH_SIZE", 100))
    
    # ─── Request Configuration ───
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", 60))  # seconds
    RESPONSE_TIMEOUT: int = int(os.getenv("RESPONSE_TIMEOUT", 120))  # seconds
    MAX_REQUEST_SIZE: int = int(os.getenv("MAX_REQUEST_SIZE", 10 * 1024 * 1024))  # 10 MB
    
    # ─── CORS Configuration ───
    CORS_ALLOW_ORIGINS: list = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:5000",
    ]
    CORS_ALLOW_METHODS: list = ["*"]
    CORS_ALLOW_HEADERS: list = ["*"]
    
    # ─── Logging Configuration ───
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO" if not DEBUG else "DEBUG")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/app.log")
    LOG_FILE_SIZE: int = int(os.getenv("LOG_FILE_SIZE", 10 * 1024 * 1024))  # 10 MB
    LOG_FILE_BACKUPS: int = int(os.getenv("LOG_FILE_BACKUPS", 5))
    
    # ─── Security & Auth (for future use) ───
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    AUTH_ENABLED: bool = os.getenv("AUTH_ENABLED", "false").lower() == "true"
    TOKEN_EXPIRE_MINUTES: int = int(os.getenv("TOKEN_EXPIRE_MINUTES", 30))
    
    # ─── AI Configuration ───
    AI_TEMPERATURE: float = float(os.getenv("AI_TEMPERATURE", 0.7))
    AI_MAX_TOKENS: int = int(os.getenv("AI_MAX_TOKENS", 2000))
    AI_MODEL_BATCH_SIZE: int = int(os.getenv("AI_MODEL_BATCH_SIZE", 32))
    
    @staticmethod
    def is_production() -> bool:
        """Check if running in production"""
        return Settings.ENV == Environment.PRODUCTION.value
    
    @staticmethod
    def is_development() -> bool:
        """Check if running in development"""
        return Settings.ENV == Environment.DEVELOPMENT.value
    
    @staticmethod
    def get_config_summary() -> dict:
        """Get a summary of current configuration"""
        return {
            "environment": Settings.ENV,
            "debug": Settings.DEBUG,
            "api": f"{Settings.API_HOST}:{Settings.API_PORT}",
            "database": Settings.DATABASE_URL,
            "cache_enabled": Settings.CACHE_ENABLED,
            "scraper_retries": Settings.SCRAPER_MAX_RETRIES,
            "logging_level": Settings.LOG_LEVEL,
        }


# Global settings instance
settings = Settings()
