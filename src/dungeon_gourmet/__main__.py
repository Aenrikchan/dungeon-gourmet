"""Local server and trusted offline trace export commands."""

import argparse
from pathlib import Path

from .api import create_app
from .config import RunConfig
from .content import ROOT
from .persistence import WorldService
from .rules import Catalogue


def main():
    parser = argparse.ArgumentParser(description="Dungeon Gourmet local backend")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="Serve on 127.0.0.1 with one worker")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--data-dir", type=Path, default=Path("runs"))
    export = sub.add_parser(
        "export-traces",
        help="Trusted offline public/private export; stop the server first",
    )
    export.add_argument("--data-dir", type=Path, default=Path("runs"))
    export.add_argument("--world-id", required=True)
    export.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "serve":
        import uvicorn

        uvicorn.run(
            create_app(data_dir=args.data_dir),
            host="127.0.0.1",
            port=args.port,
            workers=1,
        )
    else:
        service = WorldService(Catalogue(ROOT), RunConfig.load(ROOT), args.data_dir)
        try:
            service.export_traces(args.world_id, args.output_dir)
        finally:
            service.close()


if __name__ == "__main__":
    main()
