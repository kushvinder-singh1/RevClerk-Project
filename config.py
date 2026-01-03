import os
from dotenv import load_dotenv

load_dotenv()

model_name = os.getenv("LLM_MODEL")
if model_name == None:
    model_name = "models/gemini-2.5-flash"
LLM_MODEL = model_name

api_key = os.getenv("GEMINI_API_KEY")
if api_key == None:
    api_key = ""
LLM_API_KEY = api_key

CHUNK_SIZE_TOKENS = 1500
CHUNK_OVERLAP_TOKENS = 200
MIN_CHUNK_SIZE = 500

ENABLE_CLEANING = True
ENABLE_CHUNKING = True
MAX_RETRIES = 3

OUTPUT_FORMAT = "json"
