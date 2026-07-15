import json
from handlers.auth import BaseHandler
from models.permission import hash_password, get_connection


class UserHandler(BaseHandler):
    """用户管理列表页"""

    def get(self):
        if not self.require_admin():
            return

        page = int(self.get_argument("page", "1"))
        page_size = 20
        keyword = self.get_argument("keyword", "")
        offset = (page - 1) * page_size

        conn = get_connection()
        cursor = conn.cursor()

        # 获取总数
        if keyword:
            cursor.execute(
                "SELECT COUNT(*) FROM sys_user WHERE username LIKE ? OR nickname LIKE ? OR phone LIKE ?",
                (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%")
            )
        else:
            cursor.execute("SELECT COUNT(*) FROM sys_user")
        total = cursor.fetchone()[0]

        # 获取分页数据
        if keyword:
            cursor.execute(
                "SELECT * FROM sys_user WHERE username LIKE ? OR nickname LIKE ? OR phone LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?",
                (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", page_size, offset)
            )
        else:
            cursor.execute(
                "SELECT * FROM sys_user ORDER BY id DESC LIMIT ? OFFSET ?",
                (page_size, offset)
            )
        users = [dict(row) for row in cursor.fetchall()]

        # 获取角色列表用于下拉选择
        cursor.execute("SELECT id, role_name FROM sys_role ORDER BY id")
        roles = [dict(row) for row in cursor.fetchall()]

        conn.close()

        total_pages = (total + page_size - 1) // page_size

        self.render(
            "user_manage.html",
            users=users,
            roles=roles,
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
            keyword=keyword
        )

    def post(self):
        if not self.require_admin():
            return

        action = self.get_argument("action", "")

        if action == "create":
            self._create_user()
        elif action == "update":
            self._update_user()
        elif action == "delete":
            self._delete_user()
        elif action == "toggle_status":
            self._toggle_status()

    def _create_user(self):
        username = self.get_argument("username", "")
        password = self.get_argument("password", "")
        nickname = self.get_argument("nickname", "")
        phone = self.get_argument("phone", "")
        email = self.get_argument("email", "")
        role_id = self.get_argument("role_id", "1")

        if not username or not password:
            self.write(json.dumps({"success": False, "message": "用户名和密码不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()

        # 检查用户名是否存在
        cursor.execute("SELECT COUNT(*) FROM sys_user WHERE username = ?", (username,))
        if cursor.fetchone()[0] > 0:
            conn.close()
            self.write(json.dumps({"success": False, "message": "用户名已存在"}, ensure_ascii=False))
            return

        cursor.execute(
            "INSERT INTO sys_user (username, password, nickname, phone, email, role_id, status) VALUES (?, ?, ?, ?, ?, ?, 1)",
            (username, hash_password(password), nickname, phone, email, int(role_id))
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "用户创建成功"}, ensure_ascii=False))

    def _update_user(self):
        user_id = self.get_argument("id", "")
        nickname = self.get_argument("nickname", "")
        phone = self.get_argument("phone", "")
        email = self.get_argument("email", "")
        role_id = self.get_argument("role_id", "1")

        if not user_id:
            self.write(json.dumps({"success": False, "message": "用户ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE sys_user SET nickname=?, phone=?, email=?, role_id=? WHERE id=?",
            (nickname, phone, email, int(role_id), int(user_id))
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "用户更新成功"}, ensure_ascii=False))

    def _delete_user(self):
        user_id = self.get_argument("id", "")

        if not user_id:
            self.write(json.dumps({"success": False, "message": "用户ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sys_user WHERE id=?", (int(user_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "用户删除成功"}, ensure_ascii=False))

    def _toggle_status(self):
        user_id = self.get_argument("id", "")
        current_user = self.current_user

        if not user_id:
            self.write(json.dumps({"success": False, "message": "用户ID不能为空"}, ensure_ascii=False))
            return

        # 超级管理员不能禁用自己
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT is_super FROM sys_user WHERE id=?", (int(user_id),))
        user = cursor.fetchone()

        if user and user['is_super'] == 1 and current_user['id'] == int(user_id):
            conn.close()
            self.write(json.dumps({"success": False, "message": "不能禁用当前登录的超级管理员"}, ensure_ascii=False))
            return

        cursor.execute("UPDATE sys_user SET status=CASE WHEN status=1 THEN 0 ELSE 1 END WHERE id=?", (int(user_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "状态更新成功"}, ensure_ascii=False))


class UserDetailHandler(BaseHandler):
    """获取单个用户详情（API）"""

    def get(self):
        user_id = self.get_argument("id", "")
        if not user_id:
            self.set_status(400)
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sys_user WHERE id=?", (int(user_id),))
        user = cursor.fetchone()
        conn.close()

        if user:
            self.write(json.dumps({"success": True, "user": dict(user)}, ensure_ascii=False))
        else:
            self.write(json.dumps({"success": False, "message": "用户不存在"}, ensure_ascii=False))
