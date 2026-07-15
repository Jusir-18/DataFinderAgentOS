import json
import os
import sys

# 直接运行本文件时补全项目根目录到 Python 路径
_this_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_this_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import tornado.web
from handlers.auth import BaseHandler
from models.permission import get_connection

class DigitalEmployeeHandler(BaseHandler):

    def get(self):
        if not self.require_admin():
            return
        keyword = self.get_argument("keyword", "")
        emp_type = self.get_argument("type", "")
        page = int(self.get_argument("page", "1"))
        page_size = int(self.get_argument("page_size", "10"))

        conn = get_connection()
        cursor = conn.cursor()

        where_clauses = ["1=1"]
        params = []
        if keyword:
            where_clauses.append("(name LIKE ? OR description LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        if emp_type:
            where_clauses.append("type = ?")
            params.append(emp_type)

        sql = f"SELECT * FROM digital_employees WHERE {' AND '.join(where_clauses)} ORDER BY id DESC"
        cursor.execute(sql, params)
        all_emps = cursor.fetchall()

        total = len(all_emps)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_emps = all_emps[start:end]

        employees = [dict(row) for row in paginated_emps]
        for emp in employees:
            if emp.get('llm_api_key'):
                key = emp['llm_api_key']
                if len(key) > 8:
                    emp['llm_api_key_masked'] = key[:4] + '****' + key[-4:]
                else:
                    emp['llm_api_key_masked'] = '****'
            if emp.get('api_headers'):
                try:
                    headers = json.loads(emp['api_headers'] or '{}')
                    if 'Authorization' in headers:
                        auth_val = headers['Authorization']
                        headers['Authorization'] = 'Bearer ****'
                        emp['api_headers'] = json.dumps(headers)
                except:
                    pass
        conn.close()

        stats = {
            'total': total,
            'llm_based': sum(1 for e in all_emps if e['type'] == 'llm_based'),
            'api_based': sum(1 for e in all_emps if e['type'] == 'api_based'),
            'active': sum(1 for e in all_emps if e['status'] == 1),
        }

        self.render(
            "digital_employee.html",
            employees=employees,
            stats=stats,
            current_type=emp_type,
            current_keyword=keyword,
            current_page=page,
            page_size=page_size,
            total_pages=(total + page_size - 1) // page_size if page_size > 0 else 1,
            xsrf_token=self.xsrf_token
        )

    def post(self):
        if not self.require_admin():
            return
        action = self.get_argument("action", "")

        if action == "upload_md":
            self._upload_md()
            return
        elif action == "get_md_list":
            self._get_md_list()
            return
        elif action == "delete_md":
            self._delete_md()
            return
        if action == "create":
            self._create()
        elif action == "update":
            self._update()
        elif action == "delete":
            self._delete()
        elif action == "toggle_status":
            self._toggle_status()
        elif action == "test_llm":
            self._test_llm()
        elif action == "test_api":
            self._test_api()


    def _upload_md(self):
        import os
        try:
            import json
            emp_id = self.get_argument("id", "")
            if not emp_id:
                self.write(json.dumps({"success": False, "message": "ID\\u4e0d\\u80fd\\u4e3a\\u7a7a"}, ensure_ascii=False))
                return
            emp_dir = os.path.join(os.path.dirname(__file__), "..", "data", "dgUser", str(emp_id))
            emp_dir = os.path.abspath(emp_dir)
            os.makedirs(emp_dir, exist_ok=True)
            uploaded = []
            files = self.request.files.get("md_files", [])
            for f in files:
                if f.get("filename", "").endswith(".md"):
                    fpath = os.path.join(emp_dir, f["filename"])
                    with open(fpath, "wb") as fh:
                        fh.write(f["body"])
                    uploaded.append(f["filename"])
            self.write(json.dumps({"success": True, "message": "\\u5df2\\u4e0a\\u4f20 " + str(len(uploaded)) + " \\u4e2a .md \\u6587\\u4ef6", "files": uploaded}, ensure_ascii=False))
        except Exception as e:
            self.write(json.dumps({"success": False, "message": str(e)}, ensure_ascii=False))

    def _get_md_list(self):
        import os, json
        emp_id = self.get_argument("id", "")
        if not emp_id:
            self.write(json.dumps({"success": False, "message": "ID\\u4e0d\\u80fd\\u4e3a\\u7a7a"}, ensure_ascii=False))
            return
        emp_dir = os.path.join(os.path.dirname(__file__), "..", "data", "dgUser", str(emp_id))
        emp_dir = os.path.abspath(emp_dir)
        if not os.path.exists(emp_dir):
            self.write(json.dumps({"success": True, "files": []}, ensure_ascii=False))
            return
        md_files = []
        for fname in sorted(os.listdir(emp_dir)):
            if fname.endswith(".md"):
                fpath = os.path.join(emp_dir, fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    fc = f.read()
                md_files.append({"name": fname, "content": fc[:1000], "size": len(fc)})
        self.write(json.dumps({"success": True, "files": md_files}, ensure_ascii=False))

    def _delete_md(self):
        import os, json
        emp_id = self.get_argument("id", "")
        fname = self.get_argument("filename", "")
        if not emp_id or not fname:
            self.write(json.dumps({"success": False, "message": "\\u53c2\\u6570\\u4e0d\\u5b8c\\u6574"}, ensure_ascii=False))
            return
        fpath = os.path.join(os.path.dirname(__file__), "..", "data", "dgUser", str(emp_id), fname)
        fpath = os.path.abspath(fpath)
        if os.path.exists(fpath):
            os.remove(fpath)
            self.write(json.dumps({"success": True, "message": "\\u6587\\u4ef6\\u5df2\\u5220\\u9664"}, ensure_ascii=False))
        else:
            self.write(json.dumps({"success": False, "message": "\\u6587\\u4ef6\\u4e0d\\u5b58\\u5728"}, ensure_ascii=False))

class DigitalEmployeeDetailHandler(BaseHandler):
    def get(self):
        if not self.require_admin(): return
        emp_id = self.get_argument("id", "")
        if not emp_id: return self.write(json.dumps({"success":False,"message":"ID不能为空"},ensure_ascii=False))
        conn = get_connection(); cursor = conn.cursor()
        cursor.execute("SELECT * FROM digital_employees WHERE id=?", (int(emp_id),))
        emp = cursor.fetchone(); conn.close()
        if emp:
            e = dict(emp)
            if e.get("llm_api_key"):
                k = e["llm_api_key"]
                e["llm_api_key_masked"] = (k[:4]+"****"+k[-4:]) if len(k)>8 else "****"
            if e.get("api_headers"):
                try:
                    h = json.loads(e["api_headers"])
                    if "Authorization" in h: h["Authorization"] = "Bearer ****"; e["api_headers"] = json.dumps(h)
                except: pass
            self.write(json.dumps({"success":True,"employee":e},ensure_ascii=False))
        else:
            self.write(json.dumps({"success":False,"message":"数字员工不存在"},ensure_ascii=False))

class DigitalEmployeeCRUDHandler(BaseHandler):
    def post(self):
        if not self.require_admin(): return
        try:
            data = json.loads(self.request.body.decode("utf-8"))
            action = data.get("action","")
            if action == "create": result = self._create(data)
            elif action == "update": result = self._update(data)
            elif action == "delete": result = self._delete(data)
            elif action == "toggle_status": result = self._toggle_status(data)
            elif action == "get_md_list": result = self._get_md_list(data)
            elif action == "delete_md": result = self._delete_md(data)
            else: result = {"success":False,"message":"未知操作"}
        except Exception as e: result = {"success":False,"message":str(e)}
        self.write(json.dumps(result, ensure_ascii=False))

    def _create(self, data):
        name = data.get("name","").strip()
        emp_type = data.get("type","llm_based")
        desc = data.get("description","")
        st = int(data.get("status",1))
        pr = int(data.get("priority",0))
        if not name: return {"success":False,"message":"名称不能为空"}
        conn = get_connection(); cur = conn.cursor()
        if emp_type == "llm_based":
            cur.execute("INSERT INTO digital_employees (name,type,description,llm_model_name,llm_api_base,llm_api_key,llm_prompt,llm_skill,llm_crawl4ai_config,status,priority) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (name,emp_type,desc,data.get("llm_model_name",""),data.get("llm_api_base","").rstrip("/"),data.get("llm_api_key",""),data.get("llm_prompt",""),data.get("llm_skill",""),json.dumps(data.get("llm_crawl4ai_config",{})),st,pr))
        elif emp_type == "api_based":
            cur.execute("INSERT INTO digital_employees (name,type,description,api_url,api_method,api_headers,api_request_template,api_response_parser,status,priority) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (name,emp_type,desc,data.get("api_url",""),data.get("api_method","POST"),json.dumps(data.get("api_headers",{})),data.get("api_request_template",""),data.get("api_response_parser",""),st,pr))
        else: conn.close(); return {"success":False,"message":"未知类型"}
        new_id = cur.lastrowid; conn.commit(); conn.close()
        return {"success":True,"message":"创建成功","id":new_id}

    def _update(self, data):
        eid = data.get("id"); name = data.get("name","").strip()
        if not eid or not name: return {"success":False,"message":"ID和名称不能为空"}
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT * FROM digital_employees WHERE id=?",(int(eid),))
        emp = cur.fetchone()
        if not emp: conn.close(); return {"success":False,"message":"不存在"}
        et = emp["type"]
        desc = data.get("description",""); st = int(data.get("status",1)); pr = int(data.get("priority",0))
        if et == "llm_based":
            ak = data.get("llm_api_key","") or emp["llm_api_key"]
            cur.execute("UPDATE digital_employees SET name=?,description=?,llm_model_name=?,llm_api_base=?,llm_api_key=?,llm_prompt=?,llm_skill=?,llm_crawl4ai_config=?,status=?,priority=? WHERE id=?",
                (name,desc,data.get("llm_model_name",""),data.get("llm_api_base","").rstrip("/"),ak,data.get("llm_prompt",""),data.get("llm_skill",""),json.dumps(data.get("llm_crawl4ai_config",{})),st,pr,int(eid)))
        elif et == "api_based":
            cur.execute("UPDATE digital_employees SET name=?,description=?,api_url=?,api_method=?,api_headers=?,api_request_template=?,api_response_parser=?,status=?,priority=? WHERE id=?",
                (name,desc,data.get("api_url",""),data.get("api_method","POST"),json.dumps(data.get("api_headers",{})),data.get("api_request_template",""),data.get("api_response_parser",""),st,pr,int(eid)))
        conn.commit(); conn.close()
        return {"success":True,"message":"更新成功"}

    def _delete(self, data):
        eid = data.get("id")
        if not eid: return {"success":False,"message":"ID不能为空"}
        conn = get_connection(); cur = conn.cursor()
        cur.execute("DELETE FROM digital_employees WHERE id=?",(int(eid),))
        conn.commit(); conn.close()
        return {"success":True,"message":"删除成功"}

    def _toggle_status(self, data):
        eid = data.get("id")
        if not eid: return {"success":False,"message":"ID不能为空"}
        conn = get_connection(); cur = conn.cursor()
        cur.execute("UPDATE digital_employees SET status=CASE WHEN status=1 THEN 0 ELSE 1 END WHERE id=?",(int(eid),))
        conn.commit(); conn.close()
        return {"success":True,"message":"状态更新成功"}

    def _get_md_list(self, data):
        eid = data.get("id","")
        if not eid: return {"success":False,"message":"ID不能为空"}
        d = os.path.join(os.path.dirname(__file__),"..","data","dgUser",str(eid))
        d = os.path.abspath(d)
        if not os.path.exists(d): return {"success":True,"files":[]}
        fs = []
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md"):
                with open(os.path.join(d,fn),"r",encoding="utf-8") as f:
                    fc = f.read()
                fs.append({"name":fn,"content":fc[:1000],"size":len(fc)})
        return {"success":True,"files":fs}

    def _delete_md(self, data):
        eid = data.get("id",""); fn = data.get("filename","")
        if not eid or not fn: return {"success":False,"message":"参数不完整"}
        p = os.path.abspath(os.path.join(os.path.dirname(__file__),"..","data","dgUser",str(eid),fn))
        if os.path.exists(p): os.remove(p); return {"success":True,"message":"已删除"}
        return {"success":False,"message":"文件不存在"}

class DigitalEmployeeSSETestHandler(BaseHandler):
    async def post(self):
        if not self.require_admin(): return
        eid = self.get_argument("id",""); prompt = self.get_argument("prompt","你好")
        if not eid: self.set_status(400); return
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT * FROM digital_employees WHERE id=?",(int(eid),))
        emp = cur.fetchone(); conn.close()
        if not emp: self.set_status(404); return
        self.set_header("Content-Type","text/event-stream")
        self.set_header("Cache-Control","no-cache")
        self.set_header("X-Accel-Buffering","no")
        emp = dict(emp)
        if emp.get("type")=="llm_based": await self._sl(emp,prompt)
        else: await self._sa(emp,prompt)

    async def _sl(self, emp, prompt):
        import urllib.request
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT * FROM model_engines WHERE is_default=1 AND status=1 LIMIT 1")
        eng = cur.fetchone(); conn.close()
        if not eng:
            eng = {"api_base":emp.get("llm_api_base","https://api.openai.com/v1"),"api_key":emp.get("llm_api_key",""),"model_name":emp.get("llm_model_name","gpt-4o-mini"),"temperature":0.7,"max_tokens":2048}
        else: eng = dict(eng)
        msgs = []
        sp = emp.get("llm_prompt","")
        if sp: msgs.append({"role":"system","content":sp})
        msgs.append({"role":"user","content":prompt})
        url = eng["api_base"].rstrip("/")+"/chat/completions"
        body = json.dumps({"model":eng["model_name"],"messages":msgs,"stream":True,"temperature":eng.get("temperature",0.7),"max_tokens":eng.get("max_tokens",2048)}).encode("utf-8")
        hdrs = {"Content-Type":"application/json","Authorization":f"Bearer {eng['api_key']}"}
        try:
            req = urllib.request.Request(url,data=body,headers=hdrs,method="POST")
            with urllib.request.urlopen(req,timeout=60) as resp:
                buf = b""
                while True:
                    c = resp.read(1024)
                    if not c: break
                    buf += c
                    while b"\n" in buf:
                        line,buf = buf.split(b"\n",1)
                        line = line.strip()
                        if not line or line==b"data: [DONE]": continue
                        if line.startswith(b"data: "):
                            try:
                                d = json.loads(line[6:].decode("utf-8","replace"))
                                ch = d.get("choices",[{}])[0].get("delta",{}).get("content","")
                                if ch:
                                    self.write(f"data: {json.dumps({'content':ch})}\n\n")
                                    self.flush()
                            except: pass
            self.write("data: [DONE]\n\n"); self.flush()
        except Exception as e:
            self.write(f"data: [ERROR] {e}\n\n"); self.flush()

    async def _sa(self, emp, prompt):
        import urllib.request
        url = emp.get("api_url","")
        if not url: self.write("data: [ERROR] URL unset\n\n"); self.flush(); return
        hdrs = {}
        try: hdrs = json.loads(emp.get("api_headers","{}"))
        except: pass
        ps = emp.get("api_request_template","").replace("{keyword}",prompt)
        url += ("&" if "?" in url else "?") + ps
        try:
            req = urllib.request.Request(url,headers=hdrs)
            with urllib.request.urlopen(req,timeout=15) as resp:
                data = resp.read().decode("utf-8","replace")
            p = emp.get("api_response_parser","text")
            if p=="json":
                try: data = json.dumps(json.loads(data),ensure_ascii=False,indent=2)
                except: pass
            self.write(f"data: {json.dumps({'content':data})}\n\n"); self.flush()
            self.write("data: [DONE]\n\n"); self.flush()
        except Exception as e:
            self.write(f"data: [ERROR] {e}\n\n"); self.flush()

class DigitalEmployeeUploadHandler(BaseHandler):
    def post(self):
        if not self.require_admin(): return
        eid = self.get_argument("id","")
        if not eid: self.write(json.dumps({"success":False,"message":"ID不能为空"},ensure_ascii=False)); return
        d = os.path.abspath(os.path.join(os.path.dirname(__file__),"..","data","dgUser",str(eid)))
        os.makedirs(d,exist_ok=True)
        ul = []
        for f in self.request.files.get("md_files",[]):
            if f.get("filename","").endswith(".md"):
                with open(os.path.join(d,f["filename"]),"wb") as fh: fh.write(f["body"])
                ul.append(f["filename"])
        self.write(json.dumps({"success":True,"message":f"已上传 {len(ul)} 个 .md 文件","files":ul},ensure_ascii=False))

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="数字员工工具")
    p.add_argument("--init-db",action="store_true",help="初始化数字员工表并写入种子数据")
    p.add_argument("--list",action="store_true",help="列出所有数字员工")
    a = p.parse_args()
    if a.init_db:
        from models.digital_employee import init_digital_employee_table, seed_digital_employees
        init_digital_employee_table(); seed_digital_employees()
        print("[OK] 表已初始化"); sys.exit(0)
    if a.list:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("SELECT id,name,type,description,status FROM digital_employees ORDER BY id")
        rows = cur.fetchall(); conn.close()
        if not rows: print("暂无数字员工")
        else:
            print(f"共 {len(rows)} 个:")
            for r in rows:
                print(f'  {r["id"]:>3}  {r["name"]:<12}  {r["type"]:<10}  {"启用" if r["status"]==1 else "停用"}  {r["description"]}')
        sys.exit(0)
    print("用法: python handlers/digital_employee.py --init-db  初始化数据库")
    print("       python handlers/digital_employee.py --list    列出数字员工")
    print(); print("启动服务器请运行: python app.py")
