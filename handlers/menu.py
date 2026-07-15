import json
from handlers.auth import BaseHandler
from models.permission import get_connection


class MenuHandler(BaseHandler):
    """菜单管理页面"""

    def get(self):
        if not self.require_admin():
            return

        role_id = self.get_argument("role_id", "1")

        conn = get_connection()
        cursor = conn.cursor()

        # 获取角色列表
        cursor.execute("SELECT * FROM sys_role ORDER BY id")
        roles = [dict(row) for row in cursor.fetchall()]

        # 获取选中的角色
        cursor.execute("SELECT * FROM sys_role WHERE id=?", (int(role_id),))
        current_role = cursor.fetchone()

        # 获取该角色的菜单（含功能详情）
        cursor.execute(
            "SELECT m.*, f.name as func_name, f.icon, f.route, f.parent_id "
            "FROM sys_menu m "
            "JOIN sys_function f ON m.function_id = f.id "
            "WHERE m.role_id=? ORDER BY m.sort_order",
            (int(role_id),)
        )
        menus = [dict(row) for row in cursor.fetchall()]

        # 获取所有可用功能
        cursor.execute("SELECT * FROM sys_function WHERE parent_id=0 ORDER BY sort_order")
        all_functions = [dict(row) for row in cursor.fetchall()]

        conn.close()

        self.render(
            "menu_manage.html",
            roles=roles,
            current_role=dict(current_role) if current_role else None,
            menus=menus,
            all_functions=all_functions,
            role_id=role_id
        )

    def post(self):
        if not self.require_admin():
            return

        action = self.get_argument("action", "")

        if action == "update_menus":
            self._update_menus()
        elif action == "reorder":
            self._reorder_menus()

    def _update_menus(self):
        role_id = self.get_argument("role_id", "")
        function_ids = self.get_argument("function_ids", "")

        if not role_id:
            self.write(json.dumps({"success": False, "message": "角色ID不能为空"}, ensure_ascii=False))
            return

        func_list = [int(x) for x in function_ids.split(",") if x] if function_ids else []

        conn = get_connection()
        cursor = conn.cursor()

        # 删除原有菜单
        cursor.execute("DELETE FROM sys_menu WHERE role_id=?", (int(role_id),))

        # 插入新菜单（只添加一级功能）
        sort_order = 1
        for func_id in func_list:
            cursor.execute(
                "INSERT INTO sys_menu (function_id, role_id, sort_order) VALUES (?, ?, ?)",
                (func_id, int(role_id), sort_order)
            )
            sort_order += 1

        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "菜单更新成功"}, ensure_ascii=False))

    def _reorder_menus(self):
        role_id = self.get_argument("role_id", "")
        orders = self.get_argument("orders", "")

        if not role_id or not orders:
            self.write(json.dumps({"success": False, "message": "参数不完整"}, ensure_ascii=False))
            return

        order_list = json.loads(orders)

        conn = get_connection()
        cursor = conn.cursor()

        for item in order_list:
            cursor.execute(
                "UPDATE sys_menu SET sort_order=? WHERE role_id=? AND function_id=?",
                (item['sort'], int(role_id), item['id'])
            )

        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "排序更新成功"}, ensure_ascii=False))


class MenuPreviewHandler(BaseHandler):
    """菜单预览（API）"""

    def get(self):
        role_id = self.get_argument("role_id", "1")

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT m.*, f.name as func_name, f.icon, f.route, f.parent_id "
            "FROM sys_menu m "
            "JOIN sys_function f ON m.function_id = f.id "
            "WHERE m.role_id=? ORDER BY m.sort_order",
            (int(role_id),)
        )
        menus = [dict(row) for row in cursor.fetchall()]

        conn.close()

        # 构建树形结构
        tree = []
        menu_map = {}
        for menu in menus:
            menu_dict = {
                'id': menu['function_id'],
                'name': menu['func_name'],
                'icon': menu['icon'],
                'route': menu['route'],
                'children': []
            }
            menu_map[menu['function_id']] = menu_dict

        for menu in menus:
            if menu['parent_id'] == 0:
                tree.append(menu_map[menu['function_id']])
            else:
                parent = menu_map.get(menu['parent_id'])
                if parent:
                    parent['children'].append(menu_map[menu['function_id']])

        self.write(json.dumps({"success": True, "menu_tree": tree}, ensure_ascii=False))
