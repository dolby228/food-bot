"""Unit tests for the _is_admin() helper in both handler modules.

The helper reads ADMIN_IDS from the module's own namespace, so we patch the
module-level attribute rather than the config module to avoid side-effects.
"""

from unittest.mock import patch

import bot.handlers.admin as admin_module
import bot.handlers.user as user_module
from bot.handlers.admin import _is_admin as admin_is_admin
from bot.handlers.user import _is_admin as user_is_admin

ADMIN_ID = 1111
REGULAR_ID = 9999


# ── user handler ──────────────────────────────────────────────────────────────

def test_user_is_admin_true():
    """Should return True when the user ID is in the admin list."""
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        assert user_is_admin(ADMIN_ID) is True


def test_user_is_admin_false():
    """Should return False when the user ID is not in the admin list."""
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        assert user_is_admin(REGULAR_ID) is False


def test_user_is_admin_empty_list():
    """Should return False when no admins are configured."""
    with patch.object(user_module, "ADMIN_IDS", []):
        assert user_is_admin(ADMIN_ID) is False


def test_user_is_admin_multiple_admins():
    """Should work correctly when multiple admin IDs are configured."""
    with patch.object(user_module, "ADMIN_IDS", [111, 222, 333]):
        assert user_is_admin(222) is True
        assert user_is_admin(444) is False


# ── admin handler ─────────────────────────────────────────────────────────────

def test_admin_handler_is_admin_true():
    """Should return True for a known admin in the admin handler module."""
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        assert admin_is_admin(ADMIN_ID) is True


def test_admin_handler_is_admin_false():
    """Should return False for a non-admin in the admin handler module."""
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        assert admin_is_admin(REGULAR_ID) is False
