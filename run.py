#!/usr/bin/env python3
"""Entry point for the Concept Memory System."""

import argparse
import webbrowser
import threading


def main():
    parser = argparse.ArgumentParser(description="Concept Memory System")
    parser.add_argument("--port", type=int, default=5000, help="Server port")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Server host")
    parser.add_argument("--no-browser", action="store_true", help="Don't auto-open browser")
    parser.add_argument("--debug", action="store_true", help="Flask debug mode")
    args = parser.parse_args()

    from server.app import create_app, socketio

    app = create_app()

    url = f"http://{args.host}:{args.port}"
    print(f"\n  ⬡ Concept Memory System")
    print(f"  Dashboard: {url}")
    print(f"  Press Ctrl+C to stop\n")

    if not args.no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    socketio.run(app, host=args.host, port=args.port,
                 debug=args.debug, use_reloader=False)


if __name__ == "__main__":
    main()
