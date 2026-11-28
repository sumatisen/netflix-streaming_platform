from django.contrib.auth.models import Group, Permission

from .models import AuditEvent


def log_audit_event(actor, action: str, target_type: str, target_id, summary: str) -> AuditEvent:
    """Record a safe operational audit entry (never store secrets)."""
    return AuditEvent.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action[:80],
        target_type=target_type[:60],
        target_id=str(target_id)[:64],
        summary=summary[:255],
    )


def ensure_staff_roles():
    """Provision least-privilege Django groups: viewer, support, catalog_editor, administrator."""
    roles = {
        "viewer": [],
        "support": ["view_supportinquiry", "change_supportinquiry", "view_user", "view_subscription"],
        "catalog_editor": [
            "view_title", "add_title", "change_title",
            "view_season", "add_season", "change_season",
            "view_episode", "add_episode", "change_episode",
            "view_genre", "add_genre", "change_genre",
            "view_mediaasset", "add_mediaasset", "change_mediaasset",
        ],
    }
    for role_name, codenames in roles.items():
        group, _ = Group.objects.get_or_create(name=role_name)
        if codenames:
            perms = Permission.objects.filter(codename__in=codenames)
            group.permissions.set(perms)

    admin_group, _ = Group.objects.get_or_create(name="administrator")
    admin_group.permissions.set(Permission.objects.all())
