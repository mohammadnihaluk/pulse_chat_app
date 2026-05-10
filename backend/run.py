import os

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BACKEND_DIR)

from ensure_deps import ensure_dependencies
ensure_dependencies()

from app import create_app, socketio

app = create_app()

if __name__ == "__main__":
    socketio.run(
        app,
        host="0.0.0.0",
        port=5010,
        debug=True,
        allow_unsafe_werkzeug=True, 
    )