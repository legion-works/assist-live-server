"""Write the README installation steps to files, so that CI runs the text for users."""

import re
import sys
from pathlib import Path

# Output file, README heading, code language, and block position under that heading.
STEPS = (
    ("compose.yaml", "## Install with Docker Compose", "yaml", 0),
    ("provision.sh", "### Provision access and start the server", "sh", 0),
    ("healthcheck.sh", "### Provision access and start the server", "sh", 1),
    ("token.sh", "### Read the integration token and check HTTP", "sh", 0),
    ("http.sh", "### Read the integration token and check HTTP", "sh", 1),
    ("speech.sh", "### Test STT and TTS before Home Assistant setup", "sh", 0),
)


def steps(readme: str) -> dict[str, str]:
    result = {}
    for name, heading, language, position in STEPS:
        parts = readme.split(f"\n{heading}\n")
        if len(parts) != 2:
            raise ValueError(f"heading not found one time: {heading}")
        section = re.split(r"\n#{2,3} ", parts[1], maxsplit=1)[0]
        blocks = re.findall(rf"^```{language}\n(.*?)^```$", section, re.M | re.S)
        if len(blocks) <= position:
            raise ValueError(f"code block not found: {name}")
        result[name] = blocks[position]
    return result


def main() -> None:
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=True)
    for name, text in steps(source.read_text(encoding="utf-8")).items():
        (target / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
