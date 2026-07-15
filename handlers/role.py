import json
from handlers.auth import BaseHandler
from models.permission import get_connection


class RoleHandler(BaseHandler):
    """角色管理列表页"""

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
                "SELECT COUNT(*) FROM sys_role WHERE role_name LIKE ? OR role_code LIKE ?",
                (f"%{keyword}%", f"%{keyword}%")
            )
        else:
            cursor.execute("SELECT COUNT(*) FROM sys_role")
        total = cursor.fetchone()[0]

        # 获取分页数据
        if keyword:
            cursor.execute(
                "SELECT * FROM sys_role WHERE role_name LIKE ? OR role_code LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?",
                (f"%{keyword}%", f"%{keyword}%", page_size, offset)
            )
        else:
            cursor.execute(
                "SELECT * FROM sys_role ORDER BY id DESC LIMIT ? OFFSET ?",
                (page_size, offset)
            )
        roles = [dict(row) for row in cursor.fetchall()]

        conn.close()
        total_pages = (total + page_size - 1) // page_size

        self.render(
            "role_manage.html",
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
            self._create_role()
        elif action == "update":
            self._update_role()
        elif action == "delete":
            self._delete_role()
        elif action == "bind_functions":
            self._bind_functions()

    def _create_role(self):
        role_code = self.get_argument("role_code", "")
        role_name = self.get_argument("role_name", "")
        description = self.get_argument("description", "")

        if not role_code or not role_name:
            self.write(json.dumps({"success": False, "message": "角色编码和名称不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO sys_role (role_code, role_name, description, status) VALUES (?, ?, ?, 1)",
            (role_code, role_name, description)
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "角色创建成功"}, ensure_ascii=False))

    def _update_role(self):
        role_id = self.get_argument("id", "")
        role_name = self.get_argument("role_name", "")
        description = self.get_argument("description", "")

        if not role_id:
            self.write(json.dumps({"success": False, "message": "角色ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT is_default FROM sys_role WHERE id=?", (int(role_id),))
        role = cursor.fetchone()

        if role and role['is_default'] == 1:
            conn.close()
            self.write(json.dumps({"success": False, "message": "默认角色不允许修改"}, ensure_ascii=False))
            return

        cursor.execute(
            "UPDATE sys_role SET role_name=?, description=? WHERE id=?",
            (role_name, description, int(role_id))
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "角色更新成功"}, ensure_ascii=False))

    def _delete_role(self):
        role_id = self.get_argument("id", "")

        if not role_id:
            self.write(json.dumps({"success": False, "message": "角色ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT is_default FROM sys_role WHERE id=?", (int(role_id),))
        role = cursor.fetchone()

        if role and role['is_default'] == 1:
            conn.close()
            self.write(json.dumps({"success": False, "message": "默认角色不允许删除"}, ensure_ascii=False))
            return

        cursor.execute("DELETE FROM sys_role WHERE id=?", (int(role_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "角色删除成功"}, ensure_ascii=False))

    def _bind_functions(self):
        role_id = self.get_argument("role_id", "")
        function_ids = self.get_argument("function_ids", "")

        if not role_id:
            self.write(json.dumps({"success": False, "message": "角色ID不能为空"}, ensure_ascii=False))
            return

        func_list = [int(x) for x in function_ids.split(",") if x] if function_ids else []

        conn = get_connection()
        cursor = conn.cursor()

        # 先删除原有绑定
        cursor.execute("DELETE FROM sys_role_function WHERE role_id=?", (int(role_id),))

        # 批量插入新绑定
        for func_id in func_list:
            # 检查功能是否禁用
            cursor.execute("SELECT status FROM sys_function WHERE id=?", (func_id,))
            func = cursor.fetchone()
            if func and func['status'] == 0:
                continue  # 跳过禁用的功能
            cursor.execute(
                "INSERT OR IGNORE INTO sys_role_function (role_id, function_id) VALUES (?, ?)",
                (int(role_id), func_id)
            )

        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "功能绑定成功"}, ensure_ascii=False))


class RoleFunctionsHandler(BaseHandler):
    """获取角色的功能列表（API）"""

    def get(self):
        role_id = self.get_argument("role_id", "")
        if not role_id:
            self.set_status(400)
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT f.* FROM sys_function f "
            "INNER JOIN sys_role_function rf ON f.id = rf.function_id "
            "WHERE rf.role_id=? ORDER BY f.parent_id, f.sort_order",
            (int(role_id),)
        )
        functions = [dict(row) for row in cursor.fetchall()]
        conn.close()

        self.write(json.dumps({"success": True, "functions": functions}, ensure_ascii=False))


class AllFunctionsHandler(BaseHandler):
    """获取所有功能树（API）"""

    def get(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sys_function ORDER BY parent_id, sort_order")
        functions = [dict(row) for row in cursor.fetchall()]
        conn.close()

        self.write(json.dumps({"success": True, "functions": functions}, ensure_ascii=False))
