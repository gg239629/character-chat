"""Default companion portraits; custom per-user avatars take precedence."""
DEFAULTS = {
    'wan': '/static/avatars/wan-v2.jpg',
    'yan': '/static/avatars/yan-v4.jpg',
    'liu': '/static/avatars/liu-v7.jpg',
}

LEGACY_DEFAULTS = {
    'wan': '/static/avatars/agent-a.svg',
    'yan': '/static/avatars/agent-b.svg',
    'liu': '/static/avatars/agent-c.svg',
}
PREVIOUS_PORTRAITS = {
    'wan': '/static/avatars/wan-v1.png',
    'yan': '/static/avatars/yan-v3.png',
    'liu': '/static/avatars/liu-v6.png',
}
APPROVED = frozenset((*DEFAULTS.values(), *LEGACY_DEFAULTS.values(), *PREVIOUS_PORTRAITS.values()))


def custom_avatar(role, custom=''):
    """A saved placeholder for this role follows its current default portrait."""
    return '' if custom in (LEGACY_DEFAULTS.get(role), PREVIOUS_PORTRAITS.get(role)) else custom


def display(role, custom=''):
    return custom_avatar(role, custom) or DEFAULTS.get(role, '')
