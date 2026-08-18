import os
import sys
import socket

try:
    from agromart import create_app
except ModuleNotFoundError as e:
    print(f"Missing dependency: {e.name}. Please run 'pip install -r requirements.txt' and ensure your virtual environment is activated.", file=sys.stderr)
    raise

app = create_app()


def _find_available_port(host, start_port=5000, max_tries=50):
    """Return the first available port starting at start_port or None if none found."""
    for port in range(start_port, start_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    return None


if __name__ == "__main__":
    host = os.environ.get("FLASK_RUN_HOST", os.environ.get("HOST", "127.0.0.1"))
    port_env = os.environ.get("FLASK_RUN_PORT", os.environ.get("PORT"))

    # Determine port: prefer env var, otherwise pick a free port starting at 5000
    if port_env:
        try:
            port = int(port_env)
        except ValueError:
            print(f"Invalid PORT value: {port_env}", file=sys.stderr)
            sys.exit(2)
        # If requested port is in use, try to find a nearby available port
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((host, port))
        except OSError:
            alt = _find_available_port(host, start_port=port + 1)
            if alt:
                print(f"Requested port {port} is in use; switching to available port {alt}.")
                port = alt
            else:
                print(f"Requested port {port} is in use and no alternative port found. Please free the port or set PORT to a different value.", file=sys.stderr)
                sys.exit(1)
    else:
        port = _find_available_port(host, start_port=5000)
        if not port:
            print("No available ports found starting at 5000. Please free a port or set PORT environment variable.", file=sys.stderr)
            sys.exit(1)

    # Default to non-debug mode to avoid the reloader causing the parent process to exit
    debug = os.environ.get("FLASK_DEBUG", os.environ.get("DEBUG", "False")).lower() in ("1", "true", "yes")

    print(f"Starting Flask development server on http://{host}:{port} (debug={debug})")

    try:
        # Use the normal Flask dev server for development. In production use a WSGI server (gunicorn/waitress).
        app.run(host=host, port=port, debug=debug)
    except OSError as e:
        print("Failed to start server:", e, file=sys.stderr)
        print("If the port is already in use check running processes or set the PORT environment variable to a different port.", file=sys.stderr)
        sys.exit(1)
        