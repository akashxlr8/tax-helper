"""
Entry point for TaxSathi.
Starts the Flask API server on 127.0.0.1:5000.

Usage:
  1. Copy .env.example to .env and add your API key
  2. Install dependencies: pip install -r requirements.txt
  3. Start backend: python run.py
  4. Start frontend (new terminal): streamlit run frontend/streamlit_app.py
"""
from __future__ import annotations
import os
from pathlib import Path

# Load .env file if present
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(env_file)

from app.main import create_app

if __name__ == "__main__":
    app = create_app()
    print("=" * 60)
    print("TaxSathi Backend Starting")
    print("=" * 60)
    print(f"  Provider : {os.getenv('LLM_PROVIDER', 'openai')}")
    print(f"  Model    : {os.getenv('OPENAI_MODEL') or os.getenv('ANTHROPIC_MODEL', 'gpt-4o')}")
    print(f"  DB       : {os.getenv('DB_PATH', 'data/tax_helper.db')}")
    print()
    print("  API ready at: http://127.0.0.1:5000")
    print()
    print("  To start the chat UI, open a new terminal and run:")
    print("  streamlit run frontend/streamlit_app.py")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("DEBUG", "false").lower() == "true")
