import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import hcl2

logger = logging.getLogger(__name__)


@dataclass
class ParsedResource:
    resource_type: str
    resource_name: str
    config: dict[str, Any]
    source_file: str
    approx_line: int = 0


def parse_terraform_file(file_path: str | Path) -> list[ParsedResource]:
    path = Path(file_path)
    try:
        with open(path) as f:
            parsed = hcl2.load(f)
    except Exception as exc:
        logger.error("terraform_parse_failed file=%s error=%s", path, exc)
        return []

    resources: list[ParsedResource] = []
    for resource_block in parsed.get("resource", []):
        for resource_type, instances in resource_block.items():
            for resource_name, config in instances.items():
                if isinstance(config, list):
                    config = config[0]
                resources.append(ParsedResource(
                    resource_type=resource_type,
                    resource_name=resource_name,
                    config=config if isinstance(config, dict) else {},
                    source_file=str(path),
                ))
    return resources
