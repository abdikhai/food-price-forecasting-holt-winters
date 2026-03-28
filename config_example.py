import os

class Config:
    SECRET_KEY = 'ganti-dengan-secret-key-kamu'
    
    # Ganti dengan kredensial MySQL kamu
    SQLALCHEMY_DATABASE_URI = (
        'mysql+pymysql://username:password@localhost/nama_database'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False