import json
import time
import tornado.web
import tornado.ioloop
from handlers.auth import BaseHandler
from models.permission import get_connection


class ModelEngineHandler(BaseHandler):
    """模型引擎管理页面"""

    def get(self):
        if not self.require_admin():
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM model_engines ORDER BY is_default DESC, id ASC")
        models = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # 遮蔽 api_key（只显示前后各4位）
        for m in models:
            key = m.get('api_key', '')
            if key and len(key) > 8:
                m['api_key_masked'] = key[:4] + '****' + key[-4:]
            elif key:
                m['api_key_masked'] = '****'
            else:
                m['api_key_masked'] = ''

        models_json = json.dumps(models, ensure_ascii=False)

        self.render(
            "model_engine.html",
            models=models,
            models_json=models_json,
            xsrf_token=self.xsrf_token
        )

    def post(self):
        if not self.require_admin():
            return

        action = self.get_argument("action", "")

        if action == "create":
            self._create()
        elif action == "update":
            self._update()
        elif action == "delete":
            self._delete()
        elif action == "toggle_status":
            self._toggle_status()
        elif action == "set_default":
            self._set_default()
        elif action == "test":
            self._test_connection()

    def _create(self):
        name = self.get_argument("name", "")
        provider = self.get_argument("provider", "openai")
        api_base = self.get_argument("api_base", "")
        api_key = self.get_argument("api_key", "")
        model_name = self.get_argument("model_name", "")
        description = self.get_argument("description", "")
        max_tokens = int(self.get_argument("max_tokens", "4096"))
        temperature = float(self.get_argument("temperature", "0.7"))

        if not name or not api_base or not api_key or not model_name:
            self.write(json.dumps({"success": False, "message": "名称、API地址、密钥和模型名称为必填项"}, ensure_ascii=False))
            return

        # 去掉 api_base 末尾的斜杠
        api_base = api_base.rstrip('/')

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO model_engines (name, provider, api_base, api_key, model_name, description, max_tokens, temperature, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)",
            (name, provider, api_base, api_key, model_name, description, max_tokens, temperature)
        )
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()

        self.write(json.dumps({"success": True, "message": "模型引擎创建成功", "id": new_id}, ensure_ascii=False))

    def _update(self):
        model_id = self.get_argument("id", "")
        name = self.get_argument("name", "")
        provider = self.get_argument("provider", "openai")
        api_base = self.get_argument("api_base", "")
        api_key = self.get_argument("api_key", "")
        model_name = self.get_argument("model_name", "")
        description = self.get_argument("description", "")
        max_tokens = int(self.get_argument("max_tokens", "4096"))
        temperature = float(self.get_argument("temperature", "0.7"))

        if not model_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        api_base = api_base.rstrip('/')

        conn = get_connection()
        cursor = conn.cursor()

        # 如果 api_key 为空或全是星号，保留原有的密钥
        if not api_key or api_key == '****' or set(api_key) == {'*'}:
            cursor.execute("SELECT api_key FROM model_engines WHERE id=?", (int(model_id),))
            row = cursor.fetchone()
            if row:
                api_key = row['api_key']

        cursor.execute(
            "UPDATE model_engines SET name=?, provider=?, api_base=?, api_key=?, model_name=?, "
            "description=?, max_tokens=?, temperature=? WHERE id=?",
            (name, provider, api_base, api_key, model_name, description, max_tokens, temperature, int(model_id))
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "模型引擎更新成功"}, ensure_ascii=False))

    def _delete(self):
        model_id = self.get_argument("id", "")
        if not model_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM model_engines WHERE id=?", (int(model_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "模型引擎删除成功"}, ensure_ascii=False))

    def _toggle_status(self):
        model_id = self.get_argument("id", "")
        if not model_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE model_engines SET status=CASE WHEN status=1 THEN 0 ELSE 1 END WHERE id=?",
            (int(model_id),)
        )
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "状态更新成功"}, ensure_ascii=False))

    def _set_default(self):
        model_id = self.get_argument("id", "")
        if not model_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        # 先取消所有默认
        cursor.execute("UPDATE model_engines SET is_default=0")
        # 设置当前为默认
        cursor.execute("UPDATE model_engines SET is_default=1 WHERE id=?", (int(model_id),))
        conn.commit()
        conn.close()

        self.write(json.dumps({"success": True, "message": "默认模型设置成功"}, ensure_ascii=False))

    def _test_connection(self):
        """测试模型连接"""
        model_id = self.get_argument("id", "")
        test_prompt = self.get_argument("test_prompt", "你好，请用一句话介绍你自己。")

        if not model_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM model_engines WHERE id=? AND status=1", (int(model_id),))
        model = cursor.fetchone()
        conn.close()

        if not model:
            self.write(json.dumps({"success": False, "message": "模型不存在或已禁用"}, ensure_ascii=False))
            return

        try:
            import ssl
            import urllib.request

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {model['api_key']}"
            }

            body = json.dumps({
                "model": model['model_name'],
                "messages": [{"role": "user", "content": test_prompt}],
                "max_tokens": min(model['max_tokens'], 512),
                "temperature": model['temperature'],
                "stream": False
            }).encode('utf-8')

            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            url = f"{model['api_base']}/chat/completions"
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            resp = urllib.request.urlopen(req, context=ctx, timeout=30)
            resp_data = json.loads(resp.read().decode('utf-8'))

            content = resp_data['choices'][0]['message']['content']
            usage = resp_data.get('usage', {})
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)

            # 更新token统计
            conn2 = get_connection()
            cursor2 = conn2.cursor()
            cursor2.execute(
                "UPDATE model_engines SET total_prompt_tokens = total_prompt_tokens + ?, "
                "total_completion_tokens = total_completion_tokens + ?, request_count = request_count + 1 "
                "WHERE id=?",
                (prompt_tokens, completion_tokens, int(model_id))
            )
            conn2.commit()
            conn2.close()

            self.write(json.dumps({
                "success": True,
                "message": "连接测试成功",
                "response": content[:500],
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens
                }
            }, ensure_ascii=False))

        except Exception as e:
            self.write(json.dumps({"success": False, "message": f"连接失败: {str(e)}"}, ensure_ascii=False))


class ModelEngineDetailHandler(BaseHandler):
    """获取单个模型详情"""

    def get(self):
        model_id = self.get_argument("id", "")
        if not model_id:
            self.set_status(400)
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM model_engines WHERE id=?", (int(model_id),))
        model = cursor.fetchone()
        conn.close()

        if model:
            m = dict(model)
            key = m.get('api_key', '')
            if key and len(key) > 8:
                m['api_key_masked'] = key[:4] + '****' + key[-4:]
            else:
                m['api_key_masked'] = '****'
            self.write(json.dumps({"success": True, "model": m}, ensure_ascii=False))
        else:
            self.write(json.dumps({"success": False, "message": "模型不存在"}, ensure_ascii=False))


class ModelEngineSSEHandler(BaseHandler):
    """SSE 流式测试接口"""

    async def get(self):
        if not self.require_admin():
            return

        model_id = self.get_argument("id", "")
        test_prompt = self.get_argument("prompt", "你好，请用一句话介绍你自己。")

        if not model_id:
            self.set_status(400)
            self.finish()
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM model_engines WHERE id=? AND status=1", (int(model_id),))
        model = cursor.fetchone()
        conn.close()

        if not model:
            self.set_status(404)
            self.write("data: {\"error\":\"模型不可用\"}\n\n")
            self.finish()
            return

        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")
        self.set_header("X-Accel-Buffering", "no")

        try:
            import ssl
            import urllib.request

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {model['api_key']}"
            }

            body = json.dumps({
                "model": model['model_name'],
                "messages": [{"role": "user", "content": test_prompt}],
                "max_tokens": min(model['max_tokens'], 1024),
                "temperature": model['temperature'],
                "stream": True
            }).encode('utf-8')

            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            url = f"{model['api_base']}/chat/completions"
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            resp = urllib.request.urlopen(req, context=ctx, timeout=120)

            full_content = ""
            token_count = 0

            for line_bytes in resp:
                line = line_bytes.decode('utf-8', errors='ignore').strip()
                if not line or not line.startswith("data: "):
                    continue

                data_str = line[6:]
                if data_str == "[DONE]":
                    break

                try:
                    chunk = json.loads(data_str)
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content", "")
                    if content:
                        full_content += content
                        token_count += 1
                        safe_content = json.dumps({"token": content, "count": token_count})
                        self.write(f"data: {safe_content}\n\n")
                        await self.flush()
                except (json.JSONDecodeError, KeyError):
                    continue

            # 更新token统计
            conn2 = get_connection()
            cursor2 = conn2.cursor()
            cursor2.execute(
                "UPDATE model_engines SET total_completion_tokens = total_completion_tokens + ?, "
                "request_count = request_count + 1 WHERE id=?",
                (token_count, int(model_id))
            )
            conn2.commit()
            conn2.close()

            self.write(f"data: {{\"done\": true, \"total_tokens\": {token_count}, \"full\": {json.dumps(full_content[:300])}}}\n\n")
            await self.flush()

        except Exception as e:
            self.write(f"data: {{\"error\": \"{str(e)}\"}}\n\n")
            await self.flush()


class ModelEngineStatsHandler(BaseHandler):
    """获取模型Token统计数据"""

    def get(self):
        if not self.require_admin():
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, model_name, provider, is_default, status,
                   total_prompt_tokens, total_completion_tokens,
                   request_count, max_tokens
            FROM model_engines ORDER BY is_default DESC, id ASC
        """)
        models = [dict(row) for row in cursor.fetchall()]
        conn.close()

        self.write(json.dumps({"success": True, "models": models}, ensure_ascii=False))
