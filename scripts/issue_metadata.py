"""Resolve GitHub metadata names independently from canonical project IDs."""


def all_pages(api, path):
    separator = '&' if '?' in path else '?'
    page = 1
    while True:
        rows = api('GET', f'{path}{separator}per_page=100&page={page}')
        yield from rows
        if len(rows) < 100:
            return
        page += 1


def existing_name(names, desired, previous, apply_migration):
    """Return the source and resulting names while protecting existing associations."""
    if previous is None or previous not in names:
        return desired, desired
    if desired in names:
        raise ValueError(f'Both {previous!r} and {desired!r} exist. Reconcile their issue associations before syncing.')
    return previous, desired if apply_migration else previous
