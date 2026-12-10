import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]
SECRET_KEY = os.environ["SECRET_KEY"]
TOKEN_TTL_MINUTES = int(
    os.getenv("TOKEN_TTL_MINUTES", "480")
)