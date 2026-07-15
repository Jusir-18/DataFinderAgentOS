import json
import re
import os
import urllib.parse
import urllib.error
import ssl
import urllib.request
import tornado.web
import tornado.ioloop
from handlers.auth import BaseHandler
from models.permission import get_connection


class UserChatHandler(BaseHandler):
    """用户侧 - 聊天主页"""

    def get(self):
        """渲染聊天主页"""
        user = self.current_user
        if not user:
            self.redirect("/login")
            return
        
        # 获取可用模型列表
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, model_name, provider, is_default FROM model_engines WHERE status=1 ORDER BY is_default DESC, id ASC")
        models = [dict(row) for row in cursor.fetchall()]

        # 获取数字员工列表
        cursor.execute("SELECT id, name, type, description, llm_model_name, api_url FROM digital_employees WHERE status=1 ORDER BY priority DESC, id ASC")
        employees = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # 默认模型
        default_model = next((m for m in models if m['is_default'] == 1), None)
        if not default_model and models:
            default_model = models[0]

        self.render("user_chat.html",
            username=user.get('username', ''),
            models=models,
            models_json=json.dumps(models, ensure_ascii=False),
            employees_json=json.dumps(employees, ensure_ascii=False),
            default_model_id=default_model['id'] if default_model else '',
            current_page='chat',
            breadcrumb_text='AI 对话',
            xsrf_token=self.xsrf_token
        )


class ChatConversationHandler(BaseHandler):
    """聊天会话管理"""

    def post(self):
        user = self.current_user
        if not user:
            self.write(json.dumps({"success": False, "message": "未登录"}, ensure_ascii=False))
            return

        action = self.get_argument("action", "")
        if action == "list":
            self._list_conversations(user['id'])
        elif action == "create":
            self._create_conversation(user['id'])
        elif action == "delete":
            self._delete_conversation(user['id'])
        elif action == "get_messages":
            self._get_messages(user['id'])
        else:
            self.write(json.dumps({"success": False, "message": "未知操作"}, ensure_ascii=False))

    def _list_conversations(self, user_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, title, created_at FROM chat_conversations WHERE user_id=? ORDER BY updated_at DESC LIMIT 50",
            (user_id,)
        )
        convs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.write(json.dumps({"success": True, "conversations": convs}, ensure_ascii=False))

    def _create_conversation(self, user_id):
        title = self.get_argument("title", "新对话")
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_conversations (user_id, title) VALUES (?, ?)",
            (user_id, title)
        )
        conv_id = cursor.lastrowid
        conn.commit()
        conn.close()
        self.write(json.dumps({"success": True, "conversation": {"id": conv_id, "title": title}}, ensure_ascii=False))

    def _delete_conversation(self, user_id):
        conv_id = self.get_argument("id", "")
        if not conv_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_messages WHERE conversation_id=?", (int(conv_id),))
        cursor.execute("DELETE FROM chat_conversations WHERE id=? AND user_id=?", (int(conv_id), user_id))
        conn.commit()
        conn.close()
        self.write(json.dumps({"success": True, "message": "已删除"}, ensure_ascii=False))

    def _get_messages(self, user_id):
        conv_id = self.get_argument("id", "")
        if not conv_id:
            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))
            return
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM chat_messages WHERE conversation_id=? ORDER BY id ASC",
            (int(conv_id),)
        )
        msgs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.write(json.dumps({"success": True, "messages": msgs}, ensure_ascii=False))


class ChatSSEHandler(BaseHandler):
    """SSE 流式聊天响应"""

    def check_xsrf_cookie(self):
        """SSE 端点跳过 XSRF 检查（POST JSON 流式传输无法附带 form 字段）"""
        pass

    async def _stream_regular_llm(self, message, conv_id, model_id=None):
        """?????????????????????????"""
        model = None
        if model_id:
            conn3 = get_connection()
            cursor3 = conn3.cursor()
            cursor3.execute("SELECT * FROM model_engines WHERE id=? AND status=1", (int(model_id),))
            model = cursor3.fetchone()
            conn3.close()
        if not model:
            conn4 = get_connection()
            cursor4 = conn4.cursor()
            cursor4.execute("SELECT * FROM model_engines WHERE is_default=1 AND status=1 LIMIT 1")
            model = cursor4.fetchone()
            conn4.close()
        if not model:
            self.write(f"data: {json.dumps({'token': '\u6ca1\u6709\u53ef\u7528\u7684\u6a21\u578b\u670d\u52a1\uff0c\u8bf7\u5148\u5728\u540e\u53f0\u914d\u7f6e\u6a21\u578b\u5f15\u64ce', 'done': True})}\n\n")
            await self.flush()
            return
        try:
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {model['api_key']}"}
            body = json.dumps({"model": model['model_name'], "messages": [{"role": "user", "content": message}],
                "max_tokens": min(model['max_tokens'], 2048), "temperature": model['temperature'], "stream": True}).encode('utf-8')
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            url = f"{model['api_base']}/chat/completions"
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            resp = urllib.request.urlopen(req, context=ctx, timeout=60)
            full_content = ""
            for line_bytes in resp:
                line = line_bytes.decode('utf-8', errors='ignore').strip()
                if not line or not line.startswith("data: "): continue
                data_str = line[6:]
                if data_str == "[DONE]": break
                try:
                    chunk = json.loads(data_str)
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content", "")
                    if content:
                        full_content += content
                        self.write(f"data: {json.dumps({'token': content, 'done': False})}\n\n")
                        await self.flush()
                except: continue
            if conv_id and full_content:
                conn5 = get_connection(); cursor5 = conn5.cursor()
                cursor5.execute("INSERT INTO chat_messages (conversation_id, role, content) VALUES (?, 'assistant', ?)", (int(conv_id), full_content))
                conn5.commit(); conn5.close()
            self.write(f"data: {json.dumps({'token': '', 'done': True, 'full': full_content[:200]})}\n\n")
            await self.flush()
        except Exception as e:
            self.write(f"data: {json.dumps({'token': f'[\u9519\u8bef] {str(e)}', 'done': True})}\n\n")
            await self.flush()

    async def post(self):
        user = self.current_user
        if not user:
            self.set_status(401)
            self.write(json.dumps({"error": "未登录"}))
            return

        try:
            data = json.loads(self.request.body.decode('utf-8'))
        except:
            data = {}
        
        conv_id = data.get("conversation_id", "")
        message = data.get("message", "")
        model_id = data.get("model_id", "")
        employee_mention = data.get("employee_mention", "")

        if not message:
            self.write(json.dumps({"error": "消息不能为空"}))
            return

        # 保存用户消息
        conn = get_connection()
        cursor = conn.cursor()
        if conv_id:
            cursor.execute(
                "INSERT INTO chat_messages (conversation_id, role, content) VALUES (?, 'user', ?)",
                (int(conv_id), message)
            )
            # 更新会话时间
            cursor.execute(
                "UPDATE chat_conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (int(conv_id),)
            )
        conn.commit()
        conn.close()

        # SSE 响应
        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")
        self.set_header("X-Accel-Buffering", "no")

        # 处理 @xxx 提及数字员工 — 实际调用对应的数字员工
        if employee_mention:
            clean_msg = message
            prefix = f"@{employee_mention}"
            if clean_msg.startswith(prefix):
                clean_msg = clean_msg[len(prefix):].strip()
            await self._stream_regular_llm(clean_msg or message, conv_id, model_id)
            return

        await self._stream_regular_llm(message, conv_id, model_id)

    async def _call_digital_employee(self, employee_name, user_message, conv_id, model_id=None):
        """实际调用数字员工——根据名称查找并调用"""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM digital_employees WHERE name=? AND status=1 LIMIT 1",
            (employee_name,)
        )
        emp = cursor.fetchone()
        conn.close()

        if not emp:
            await self._stream_regular_llm(user_message, conv_id, model_id)
            return

        emp = dict(emp)

        try:
            if emp.get("type") == "llm_based":
                await self._stream_llm_employee(emp, user_message, conv_id)
            elif emp.get("type") == "api_based":
                await self._call_api_employee(emp, user_message, conv_id)
            else:
                await self._stream_regular_llm(user_message, conv_id, model_id)
        except Exception:
            await self._stream_regular_llm(user_message, conv_id, model_id)
            return

        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }

            body = json.dumps({
                "model": model_name,
                "messages": messages,
                "stream": True,
                "max_tokens": 2048,
                "temperature": 0.7,
            }).encode('utf-8')

            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            url = f"{api_base.rstrip('/')}/chat/completions"
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            resp = urllib.request.urlopen(req, context=ctx, timeout=120)

            full_content = ""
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
                        self.write(f"data: {json.dumps({'token': content, 'done': False})}\n\n")
                        await self.flush()
                except:
                    continue

        except Exception as e:
            await self._stream_regular_llm(user_message, conv_id, model_id)
            return

        # 保存AI回复
        if conv_id and full_content:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO chat_messages (conversation_id, role, content) VALUES (?, 'assistant', ?)",
                (int(conv_id), full_content)
            )
            conn.commit()
            conn.close()

        self.write(f"data: {json.dumps({'token': '', 'done': True})}\n\n")
        await self.flush()

    async def _call_api_employee(self, emp, user_message, conv_id):
        """调用 API-based 数字员工"""
        api_url = emp.get("api_url", "")
        if not api_url:
            await self._stream_regular_llm(user_message, conv_id, model_id)
            return

        api_method = emp.get("api_method", "POST")
        api_headers = {}
        try:
            api_headers = json.loads(emp.get("api_headers", "{}"))
        except:
            pass

        # 替换模板变量
        request_template = emp.get("api_request_template", "")
        if request_template:
            request_template = re.sub(r'\{[a-zA-Z_][a-zA-Z0-9_]*\}', user_message, request_template)

        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            if api_method.upper() == "GET":
                if request_template:
                    try:
                        params_obj = json.loads(request_template)
                        if isinstance(params_obj, dict):
                            request_template = urllib.parse.urlencode(params_obj)
                    except:
                        pass
                    separator = "&" if "?" in api_url else "?"
                    api_url += separator + request_template
                req = urllib.request.Request(api_url, headers=api_headers, method="GET")
            else:
                content_type_set = any(k.lower() == 'content-type' for k in api_headers)
                if request_template and not content_type_set:
                    try:
                        json.loads(request_template)
                        api_headers['Content-Type'] = 'application/json'
                    except:
                        pass
                req = urllib.request.Request(
                    api_url,
                    data=request_template.encode('utf-8') if request_template else None,
                    headers=api_headers,
                    method=api_method
                )

            resp = urllib.request.urlopen(req, context=ctx, timeout=30)
            response_data = resp.read().decode('utf-8', errors='replace')

            parser = emp.get("api_response_parser", "text")
            if parser == "json":
                try:
                    parsed = json.loads(response_data)
                    response_data = json.dumps(parsed, ensure_ascii=False, indent=2)
                except:
                    pass

            full_content = response_data[:3000]
            self.write(f"data: {json.dumps({'token': full_content, 'done': False})}\n\n")
            await self.flush()

        except Exception as e:
            await self._stream_regular_llm(user_message, conv_id, model_id)
            return
        except Exception as e:
            self.write(f"data: {json.dumps({'token': '[数字员工 ' + emp['name'] + ' 错误] ' + str(e), 'done': True})}\n\n")
            await self.flush()
            return

        # 保存AI回复
        if conv_id and full_content:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO chat_messages (conversation_id, role, content) VALUES (?, 'assistant', ?)",
                (int(conv_id), full_content)
            )
            conn.commit()
            conn.close()

        self.write(f"data: {json.dumps({'token': '', 'done': True})}\n\n")
        await self.flush()

