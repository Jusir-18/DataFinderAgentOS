import json
from handlers.auth import BaseHandler
from models.permission import get_connection


class AdminHandler(BaseHandler):
    """后台管理主页 - 仪表盘"""

    def get(self):
        if not self.require_admin():
            return

        username = self.current_user['username']
        self.render(
            "admin.html",
            username=username,
            current_page="dashboard",
            breadcrumb_text="工作台"
        )
