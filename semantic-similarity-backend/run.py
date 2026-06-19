"""
    Local development entry point.

    Use this file to run the Flask application directly in development.
    In production, run the app via a WSGI server (e.g., gunicorn) and point it at `app`.
"""

from app.__init__ import create_app
import sys
import os

#sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))
app = create_app()

if __name__ == '__main__':
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)

    #app.run(host="0.0.0.0", debug=True)
