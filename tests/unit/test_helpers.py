from unittest.mock import patch
import bot.handlers.user as user_module
import bot.handlers.admin as admin_module
from bot.handlers.user import _is_admin as user_is_admin
from bot.handlers.admin import _is_admin as admin_is_admin

ADMIN_ID = 1111
REGULAR_ID = 9999


def test_user_is_admin_true():
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        assert user_is_admin(ADMIN_ID) is True


def test_user_is_admin_false():
    with patch.object(user_module, "ADMIN_IDS", [ADMIN_ID]):
        assert user_is_admin(REGULAR_ID) is False


def test_user_is_admin_empty_list():
    with patch.object(user_module, "ADMIN_IDS", []):
        assert user_is_admin(ADMIN_ID) is False


def test_user_is_admin_multiple_admins():
    with patch.object(user_module, "ADMIN_IDS", [111, 222, 333]):
        assert user_is_admin(222) is True
        assert user_is_admin(444) is False


def test_admin_handler_is_admin_true():
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        assert admin_is_admin(ADMIN_ID) is True


def test_admin_handler_is_admin_false():
    with patch.object(admin_module, "ADMIN_IDS", [ADMIN_ID]):
        assert admin_is_admin(REGULAR_ID) is False
