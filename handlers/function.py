import json
from handlers.auth import BaseHandler
from models.permission import get_connection


class FunctionHandler(BaseHandler):
    """功能管理列表页"""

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
                "SELECT COUNT(*) FROM sys_function WHERE name LIKE ?",
                (f"%{keyword}%",)
            )
        else:
            cursor.execute("SELECT COUNT(*) FROM sys_function")
        total = cursor.fetchone()[0]

        # 获取分页数据（只显示一级功能）
        if keyword:
            cursor.execute(
                "SELECT * FROM sys_function WHERE parent_id=0 AND name LIKE ? ORDER BY sort_order LIMIT ? OFFSET ?",
                (f"%{keyword}%", page_size, offset)
            )
        else:
            cursor.execute(
                "SELECT * FROM sys_function WHERE parent_id=0 ORDER BY sort_order LIMIT ? OFFSET ?",
                (page_size, offset)
            )
        functions = [dict(row) for row in cursor.fetchall()]

        conn.close()
        total_pages = (total + page_size - 1) // page_size

        self.render(
            "function_manage.html",
            functions=functions,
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
            self._create_function()
        elif action == "update":
            self._update_function()
        elif action == "delete":
            self._delete_function()
        elif action == "toggle_status":
            self._toggle_status()

    def _create_function(self):
        parent_id = self.get_argument("parent_id", "0")
        icon = self.get_argument("icon", "")
        name = self.get_argument("name", "")
        route = self.get_argument("route", "")
        sort_order = self.get_argument("sort_order", "0")

        if not name:
            self.write(json.dumps({"success": False, "message": "功能名称不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO sys_function (parent_id, icon, name, route, sort_order, status) VALUES (?, ?, ?, ?, ?, 1)",
            (int(parent_id), icon, name, route, int(sort_order))
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "功能创建成功"}, ensure_ascii=False))

    def _update_function(self):
        func_id = self.get_argument("id", "")
        icon = self.get_argument("icon", "")
        name = self.get_argument("name", "")
        route = self.get_argument("route", "")
        sort_order = self.get_argument("sort_order", "0")

        if not func_id or not name:
            self.write(json.dumps({"success": False, "message": "功能ID和名称不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE sys_function SET icon=?, name=?, route=?, sort_order=? WHERE id=?",
            (icon, name, route, int(sort_order), int(func_id))
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "功能更新成功"}, ensure_ascii=False))

    def _delete_function(self):
        func_id = self.get_argument("id", "")

        if not func_id:
            self.write(json.dumps({"success": False, "message": "功能ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()

        # 删除子功能
        cursor.execute("DELETE FROM sys_function WHERE parent_id=?", (int(func_id),))
        # 删除角色功能绑定
        cursor.execute("DELETE FROM sys_role_function WHERE function_id=?", (int(func_id),))
        # 删除菜单
        cursor.execute("DELETE FROM sys_menu WHERE function_id=?", (int(func_id),))
        # 删除功能本身
        cursor.execute("DELETE FROM sys_function WHERE id=?", (int(func_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "功能删除成功"}, ensure_ascii=False))

    def _toggle_status(self):
        func_id = self.get_argument("id", "")

        if not func_id:
            self.write(json.dumps({"success": False, "message": "功能ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE sys_function SET status=CASE WHEN status=1 THEN 0 ELSE 1 END WHERE id=?", (int(func_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "状态更新成功"}, ensure_ascii=False))


class FunctionTreeHandler(BaseHandler):
    """获取功能树结构（API）"""

    def get(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sys_function ORDER BY parent_id, sort_order")
        functions = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # 构建树形结构
        tree = []
        func_map = {}
        for func in functions:
            func_dict = dict(func)
            func_dict['children'] = []
            func_map[func['id']] = func_dict

        for func in functions:
            if func['parent_id'] == 0:
                tree.append(func_map[func['id']])
            else:
                parent = func_map.get(func['parent_id'])
                if parent:
                    parent['children'].append(func_map[func['id']])

        self.write(json.dumps({"success": True, "tree": tree}, ensure_ascii=False))
