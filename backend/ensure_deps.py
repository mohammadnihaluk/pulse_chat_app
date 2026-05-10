import importlib
import os
import subprocess
import sys

# Directory where this file lives (backend/)
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))

# Map import name -> package name (PyPI) for error messages
REQUIRED_IMPORTS = [
    ("flask", "Flask"),
    ("flask_sqlalchemy", "Flask-SQLAlchemy"),
    ("flask_jwt_extended", "Flask-JWT-Extended"),
    ("flask_socketio", "Flask-SocketIO"),
    ("flask_cors", "Flask-CORS"),
    ("flask_bcrypt", "Flask-Bcrypt"),
    ("dotenv", "python-dotenv"),
    ("socketio", "python-socketio"),
    ("requests", "requests"),
]


def ensure_dependencies():
    missing = []
    for module_name, package_name in REQUIRED_IMPORTS:
        try:
            importlib.import_module(module_name)
        except ImportError:
            missing.append(package_name)

    if not missing:
        return

    # At least one import failed — install requirements
    req_file = os.path.join(_BACKEND_DIR, "requirements.txt")
    if not os.path.isfile(req_file):
        print(f"requirements.txt not found at {req_file}", file=sys.stderr)
        sys.exit(1)

    print("Missing dependencies detected. Installing from requirements.txt...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", req_file],
        cwd=_BACKEND_DIR,
    )
    if result.returncode != 0:
        print("Failed to install dependencies. Run manually: pip install -r requirements.txt", file=sys.stderr)
        sys.exit(result.returncode)
    print("Dependencies installed. Please run the application again.")
    sys.exit(0)
