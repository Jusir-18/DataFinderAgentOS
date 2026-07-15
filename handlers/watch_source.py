import json
from handlers.auth import BaseHandler
from models.permission import get_connection


class WatchSourceHandler(BaseHandler):
    """瞭望源管理列表页"""

    def get(self):
        if not self.require_admin():
            return

        page = int(self.get_argument("page", "1"))
        page_size = 10
        keyword = self.get_argument("keyword", "")
        offset = (page - 1) * page_size

        conn = get_connection()
        cursor = conn.cursor()

        if keyword:
            cursor.execute(
                "SELECT COUNT(*) FROM watch_sources WHERE name LIKE ? OR url LIKE ?",
                (f"%{keyword}%", f"%{keyword}%")
            )
        else:
            cursor.execute("SELECT COUNT(*) FROM watch_sources")
        total = cursor.fetchone()[0]

        if keyword:
            cursor.execute(
                "SELECT * FROM watch_sources WHERE name LIKE ? OR url LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?",
                (f"%{keyword}%", f"%{keyword}%", page_size, offset)
            )
        else:
            cursor.execute(
                "SELECT * FROM watch_sources ORDER BY id DESC LIMIT ? OFFSET ?",
                (page_size, offset)
            )
        sources = [dict(row) for row in cursor.fetchall()]
        conn.close()

        total_pages = (total + page_size - 1) // page_size

        # 构建JS安全的sources数据（避免headers中的双引号破坏JS字符串）
        sources_js = []
        for s in sources:
            sources_js.append({
                "id": s['id'],
                "name": s['name'],
                "headers": s['headers'] or '{}'
            })
        sources_json = json.dumps(sources_js, ensure_ascii=False)

        self.render(
            "watch_source_manage.html",
            sources=sources,
            sources_json=sources_json,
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
            self._create_source()
        elif action == "update":
            self._update_source()
        elif action == "delete":
            self._delete_source()
        elif action == "toggle_status":
            self._toggle_status()
        elif action == "test":
            self._test_source()

    def _create_source(self):
        name = self.get_argument("name", "")
        url = self.get_argument("url", "")
        method = self.get_argument("method", "GET")
        headers = self.get_argument("headers", "{}")
        description = self.get_argument("description", "")

        if not name or not url:
            self.write(json.dumps({"success": False, "message": "名称和URL不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO watch_sources (name, url, method, headers, description, status) VALUES (?, ?, ?, ?, ?, 1)",
            (name, url, method, headers, description)
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "瞭望源创建成功"}, ensure_ascii=False))

    def _update_source(self):
        source_id = self.get_argument("id", "")
        name = self.get_argument("name", "")
        url = self.get_argument("url", "")
        method = self.get_argument("method", "GET")
        headers = self.get_argument("headers", "{}")
        description = self.get_argument("description", "")

        if not source_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE watch_sources SET name=?, url=?, method=?, headers=?, description=? WHERE id=?",
            (name, url, method, headers, description, int(source_id))
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "瞭望源更新成功"}, ensure_ascii=False))

    def _delete_source(self):
        source_id = self.get_argument("id", "")
        if not source_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM watch_records WHERE source_id=?", (int(source_id),))
        cursor.execute("DELETE FROM watch_sources WHERE id=?", (int(source_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "瞭望源删除成功"}, ensure_ascii=False))

    def _toggle_status(self):
        source_id = self.get_argument("id", "")
        if not source_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE watch_sources SET status=CASE WHEN status=1 THEN 0 ELSE 1 END WHERE id=?",
            (int(source_id),)
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "状态更新成功"}, ensure_ascii=False))

    def _test_source(self):
        """测试采集源连通性"""
        import urllib.request
        import ssl

        source_id = self.get_argument("id", "")
        test_keyword = self.get_argument("test_keyword", "四川")

        if not source_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM watch_sources WHERE id=?", (int(source_id),))
        source = cursor.fetchone()
        conn.close()

        if not source:
            self.write(json.dumps({"success": False, "message": "瞭望源不存在"}, ensure_ascii=False))
            return

        try:
            from urllib.parse import quote
            url_template = source['url']
            url = url_template.replace("{keyword}", quote(test_keyword)).replace("{pn}", "0")
            headers = json.loads(source['headers']) if source['headers'] else {}

            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            req = urllib.request.Request(url, headers=headers)
            resp = urllib.request.urlopen(req, context=ctx, timeout=15)
            content = resp.read().decode('utf-8', errors='ignore')

            self.write(json.dumps({
                "success": True,
                "message": f"连接成功，响应长度: {len(content)} 字符",
                "preview": content[:500]
            }, ensure_ascii=False))
        except Exception as e:
            self.write(json.dumps({"success": False, "message": f"连接失败: {str(e)}"}, ensure_ascii=False))


class WatchSourceDetailHandler(BaseHandler):
    """获取单个瞭望源详情"""

    def get(self):
        source_id = self.get_argument("id", "")
        if not source_id:
            self.set_status(400)
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM watch_sources WHERE id=?", (int(source_id),))
        source = cursor.fetchone()
        conn.close()

        if source:
            self.write(json.dumps({"success": True, "source": dict(source)}, ensure_ascii=False))
        else:
            self.write(json.dumps({"success": False, "message": "瞭望源不存在"}, ensure_ascii=False))
