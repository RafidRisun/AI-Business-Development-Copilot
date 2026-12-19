import re

from app.core.evidence import invalid
from app.index import digest, tokenizer


def passages(text):
    """A reviewer selects whole propositions. Never overlap permission boundaries."""
    headings = []
    lines = text.splitlines(keepends=True)
    offset = 0
    paragraph = None
    table = None
    for line in [*lines, ""]:
        heading = re.match(r"^(#{1,6})\s+(.+)", line)
        row = line.strip().startswith("|") and line.strip().endswith("|")
        if paragraph is not None and (heading or row or not line.strip()):
            end = len(text[:offset].rstrip())
            yield paragraph, end, " / ".join(h for _, h in headings)
            paragraph = None
        if heading:
            depth = len(heading[1])
            headings = [h for h in headings if h[0] < depth]
            headings.append((depth, heading[2].strip()))
        elif row:
            if table is None:
                table = line.strip()
            elif not re.fullmatch(r"[\s|:-]+", line):
                yield (
                    offset,
                    offset + len(line.rstrip()),
                    " / ".join([h for _, h in headings] + [table]),
                )
        elif line.strip() and paragraph is None:
            paragraph = offset
        if not row:
            table = None
        offset += len(line)


def chunks(text):
    result = []
    for ordinal, (start, end, section) in enumerate(passages(text)):
        if ordinal >= 1000:
            raise invalid()
        excerpt = text[start:end]
        count = len(tokenizer().encode(section + "\n" + excerpt).ids)
        result.append((ordinal, section, start, end, digest(excerpt), count > 400))
    if not result:
        raise invalid()
    return result
