"""Default companion portraits; custom per-user avatars take precedence."""
DEFAULTS = {
    'wan': '/static/avatars/wan-v1.png',
    'yan': '/static/avatars/yan-v3.png',
    'liu': '/static/avatars/liu-v6.png',
}

LEGACY_DEFAULTS = {
    'wan': '/static/avatars/agent-a.svg',
    'yan': '/static/avatars/agent-b.svg',
    'liu': '/static/avatars/agent-c.svg',
}
APPROVED = frozenset((*DEFAULTS.values(), *LEGACY_DEFAULTS.values()))


def custom_avatar(role, custom=''):
    """A saved placeholder for this role follows its current default portrait."""
    return '' if custom == LEGACY_DEFAULTS.get(role) else custom


def display(role, custom=''):
    return custom_avatar(role, custom) or DEFAULTS.get(role, '')
