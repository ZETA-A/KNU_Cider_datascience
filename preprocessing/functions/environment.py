def read_environment(path):
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        name, value = line.removeprefix('export ').split('=', 1)
        value = value.strip()
        if value[:1] in {'"', "'"}:
            value = value[1:].split(value[0], 1)[0]
        else:
            value = value.split(' #', 1)[0].strip()
        if value:
            values[name.strip()] = value
    return values


def hide_keys(text, values):
    for value in sorted(set(values.values()), key=len, reverse=True):
        text = text.replace(value, '***')
    return text
