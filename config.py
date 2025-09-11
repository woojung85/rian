import os
class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "super-secret")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///electricerp.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
