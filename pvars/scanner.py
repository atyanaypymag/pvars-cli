'''Parse prompt files and compare declared variables with references.'''

from pathlib import Path

NAME_START = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_')
NAME_CHARS = NAME_START | set('0123456789')


def _valid_name(name: str) -> bool:
    if not name:
        return False
    if name[0] not in NAME_START:
        return False
    return all(ch in NAME_CHARS for ch in name[1:])


def _split_front_matter(text: str) -> tuple[dict[str, list[str]], str]:
    newline = chr(10)
    normalized = text.replace(chr(13) + newline, newline)
    marker = '---' + newline
    if not normalized.startswith(marker):
        return {'declared': [], 'invalid': []}, normalized
    end = normalized.find(newline + '---' + newline, 4)
    if end == -1:
        return {'declared': [], 'invalid': []}, normalized
    header = normalized[4:end]
    body = normalized[end + 5:]
    declared: list[str] = []
    invalid: list[str] = []
    for line in header.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if not stripped.startswith('vars:'):
            continue
        raw = stripped[5:].strip()
        for item in raw.split(','):
            name = item.strip()
            if not name:
                continue
            if _valid_name(name):
                if name not in declared:
                    declared.append(name)
            else:
                invalid.append(name)
    return {'declared': declared, 'invalid': invalid}, body


def extract_references(text: str) -> list[str]:
    refs: set[str] = set()
    index = 0
    length = len(text)
    while index < length:
        ch = text[index]
        if ch != '$':
            index += 1
            continue
        index += 1
        if index >= length:
            break
        if text[index] == '{':
            end = text.find('}', index + 1)
            if end == -1:
                break
            name = text[index + 1:end]
            if _valid_name(name):
                refs.add(name)
            index = end + 1
            continue
        start = index
        while index < length and text[index] in NAME_CHARS:
            index += 1
        name = text[start:index]
        if _valid_name(name):
            refs.add(name)
    return sorted(refs)


def scan_text(path: str | Path, text: str) -> dict[str, object]:
    meta, body = _split_front_matter(text)
    declared = list(meta['declared'])
    invalid = list(meta['invalid'])
    referenced = extract_references(body)
    declared_set = set(declared)
    referenced_set = set(referenced)
    return {
        'path': str(path),
        'declared': declared,
        'referenced': referenced,
        'unused': sorted(declared_set - referenced_set),
        'unknown': sorted(referenced_set - declared_set),
        'invalid': invalid,
    }


def scan_file(path: str | Path) -> dict[str, object]:
    prompt_path = Path(path)
    return scan_text(prompt_path, prompt_path.read_text(encoding='utf-8'))


def scan_paths(paths: list[str | Path]) -> list[dict[str, object]]:
    return [scan_file(path) for path in paths]


def summarize(results: list[dict[str, object]]) -> dict[str, object]:
    unused = sorted({name for result in results for name in result['unused']})
    unknown = sorted({name for result in results for name in result['unknown']})
    invalid = sorted({name for result in results for name in result['invalid']})
    ok = not unused and not unknown and not invalid
    return {
        'ok': ok,
        'files': results,
        'unused': unused,
        'unknown': unknown,
        'invalid': invalid,
    }
