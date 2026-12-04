"""Splitting a command line into arguments and options."""

import shlex
from dataclasses import dataclass, field


@dataclass
class Request:
    """A parsed command line."""

    name: str
    args: list[str] = field(default_factory=list)
    options: dict[str, str | bool] = field(default_factory=dict)


def parse(line: str) -> Request:
    """Parse "name arg --key value --flag". Raises ValueError on bad quotes."""
    tokens = shlex.split(line)
    if not tokens:
        return Request("")
    request = Request(tokens[0])
    index = 1
    while index < len(tokens):
        token = tokens[index]
        if token.startswith("--"):
            following = tokens[index + 1] if index + 1 < len(tokens) else None
            if following is not None and not following.startswith("--"):
                request.options[token[2:]] = following
                index += 1
            else:
                request.options[token[2:]] = True
        else:
            request.args.append(token)
        index += 1
    return request
