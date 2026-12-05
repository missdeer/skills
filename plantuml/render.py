"""Write a PlantUML service URL without making network requests."""

import argparse
from pathlib import Path
import re

if __package__:
    from .encode import SERVICE, encode
else:
    from encode import SERVICE, encode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 PlantUML source file")
    parser.add_argument("--format", choices=("svg", "png"), default="svg")
    args = parser.parse_args(argv)
    try:
        source = args.source.read_text(encoding="utf-8")
        start = re.search(r"(?m)^\s*@startuml\b[^\r\n]*", source)
        end = re.search(r"(?m)^\s*@enduml\s*$", source)
        if start is None or end is None or start.end() > end.start():
            parser.error("source must contain ordered @startuml and @enduml boundaries")
        url = f"{SERVICE.rstrip('/')}/{args.format}/{encode(source)}"
        output = args.source.with_suffix(".url.txt")
        with output.open("x", encoding="utf-8") as stream:
            stream.write(url + "\n")
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
