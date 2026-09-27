"""Command line.

    python -m portal seed            # demo organizations, users and 60 days of tickets
    python -m portal run             # API on http://127.0.0.1:5000 (and the built SPA, if any)
"""
import argparse

from .app import create_app


def main(argv=None):
    ap = argparse.ArgumentParser(prog="portal", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", help="database file (default instance/portal.db or $PORTAL_DB)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("seed")
    s.add_argument("--days", type=int, default=60)
    r = sub.add_parser("run")
    r.add_argument("--port", type=int, default=5000)
    args = ap.parse_args(argv)
    app = create_app({"DATABASE": args.db} if args.db else None)
    if args.cmd == "seed":
        from .seed import seed
        print(seed(app, args.days))
    else:
        app.run(port=args.port, threaded=True)


if __name__ == "__main__":
    main()
