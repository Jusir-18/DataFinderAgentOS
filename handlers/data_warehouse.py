import json
import os
import ssl

import urllib.request

from urllib.parse import quote

import re

import time

import threading

from handlers.auth import BaseHandler

from models.permission import get_connection





def _save_deep_to_desktop(title, url, content, author="", publish_time=""):
    """将深度采集结果保存到桌面 .txt 文件"""
    try:
        safe_title = re.sub(r"[\\\\/:*?<>|]", "_", str(title)[:60])
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        fname = "deep_collect_" + safe_title + "_" + timestamp + ".txt"
        desk = os.path.join(os.path.expanduser("~"), "Desktop")
        fp = os.path.join(desk, fname)
        parts = []
        parts.append("标题: " + title)
        parts.append("URL: " + url)
        parts.append("作者: " + author)
        parts.append("发布时间: " + publish_time)
        parts.append("采集时间: " + time.strftime("%Y-%m-%d %H:%M:%S"))
        parts.append("=" * 60)
        parts.append(content)
        txt = chr(10).join(parts) + chr(10)
        with open(fp, "w", encoding="utf-8") as ff:
            ff.write(txt)
    except:
        pass

class DataWarehouseHandler(BaseHandler):

    """数据仓库管理页面"""



    def get(self):

        if not self.require_admin():

            return



        page = int(self.get_argument("page", "1"))

        page_size = 15

        keyword = self.get_argument("keyword", "")

        offset = (page - 1) * page_size



        conn = get_connection()

        cursor = conn.cursor()



        if keyword:

            cursor.execute(

                "SELECT COUNT(*) FROM data_warehouse WHERE title LIKE ? OR source_name LIKE ? OR keyword LIKE ?",

                (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%")

            )

        else:

            cursor.execute("SELECT COUNT(*) FROM data_warehouse")

        total = cursor.fetchone()[0]



        if keyword:

            cursor.execute(

                "SELECT * FROM data_warehouse WHERE title LIKE ? OR source_name LIKE ? OR keyword LIKE ? "

                "ORDER BY id DESC LIMIT ? OFFSET ?",

                (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", page_size, offset)

            )

        else:

            cursor.execute(

                "SELECT * FROM data_warehouse ORDER BY id DESC LIMIT ? OFFSET ?",

                (page_size, offset)

            )

        records = [dict(row) for row in cursor.fetchall()]

        conn.close()



        total_pages = (total + page_size - 1) // page_size



        self.render(

            "data_warehouse.html",

            records=records,

            page=page,

            page_size=page_size,

            total=total,

            total_pages=total_pages,

            keyword=keyword,

            xsrf_token=self.xsrf_token

        )



    def post(self):

        if not self.require_admin():

            return



        action = self.get_argument("action", "")



        if action == "batch_save":

            self._batch_save()

        elif action == "delete":

            self._delete()

        elif action == "batch_delete":

            self._batch_delete()

        elif action == "deep_collect":

            self._deep_collect()

        elif action == "deep_collect_batch":

            self._deep_collect_batch()

        elif action == "get_deep_task":

            self._get_deep_task()

        elif action == "deep_collect_update":

            self._deep_collect_update()

        elif action == "get_deep_detail":

            self._get_deep_detail()



    def _batch_save(self):

        """批量保存采集结果到数据仓库"""

        items_json = self.get_argument("items", "[]")

        try:

            items = json.loads(items_json)

        except json.JSONDecodeError:

            self.write(json.dumps({"success": False, "message": "数据格式错误"}, ensure_ascii=False))

            return



        if not items:

            self.write(json.dumps({"success": False, "message": "没有要保存的数据"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()

        saved = 0

        skipped = 0



        for item in items:

            title = item.get("title", "")

            url = item.get("url", "")

            if not title:

                skipped += 1

                continue



            # 检查是否已存在（相同标题+URL去重）

            cursor.execute(

                "SELECT id FROM data_warehouse WHERE title=? AND url=?",

                (title, url)

            )

            if cursor.fetchone():

                skipped += 1

                continue



            cursor.execute(

                "INSERT INTO data_warehouse (title, url, summary, source_name, keyword, raw_data) "

                "VALUES (?, ?, ?, ?, ?, ?)",

                (

                    title,

                    url,

                    item.get("summary", ""),

                    item.get("source_name", ""),

                    item.get("keyword", ""),

                    json.dumps(item, ensure_ascii=False)

                )

            )

            saved += 1



        conn.commit()

        conn.close()



        self.write(json.dumps({

            "success": True,

            "message": f"保存成功：新增 {saved} 条，跳过 {skipped} 条（已存在）"

        }, ensure_ascii=False))



    def _delete(self):

        record_id = self.get_argument("id", "")

        if not record_id:

            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute("DELETE FROM data_warehouse WHERE id=?", (int(record_id),))

        conn.commit()

        conn.close()



        self.write(json.dumps({"success": True, "message": "删除成功"}, ensure_ascii=False))



    def _batch_delete(self):

        ids_json = self.get_argument("ids", "[]")

        try:

            ids = json.loads(ids_json)

        except json.JSONDecodeError:

            self.write(json.dumps({"success": False, "message": "数据格式错误"}, ensure_ascii=False))

            return



        if not ids:

            self.write(json.dumps({"success": False, "message": "没有要删除的数据"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()

        placeholders = ",".join(["?" for _ in ids])

        cursor.execute(f"DELETE FROM data_warehouse WHERE id IN ({placeholders})", ids)

        conn.commit()

        conn.close()



        self.write(json.dumps({"success": True, "message": f"已删除 {len(ids)} 条记录"}, ensure_ascii=False))





    def _get_digital_employee_collector(self):

        """查找可用的采集数字员工"""

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(

            "SELECT * FROM digital_employees WHERE name LIKE '%采集%' AND type='llm_based' AND status=1 ORDER BY priority DESC LIMIT 1"

        )

        emp = cursor.fetchone()

        if emp:

            conn.close()

            return dict(emp)

        cursor.execute(

            "SELECT * FROM digital_employees WHERE type='llm_based' AND status=1 ORDER BY priority DESC LIMIT 1"

        )

        emp = cursor.fetchone()

        conn.close()

        return dict(emp) if emp else None



    def _fetch_url_content(self, url):

        """通过 HTTP 获取 URL 内容"""

        try:

            ctx = ssl.create_default_context()

            ctx.check_hostname = False

            ctx.verify_mode = ssl.CERT_NONE

            req = urllib.request.Request(url, headers={

                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",

                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",

                "Accept-Language": "zh-CN,zh;q=0.9",

            })

            resp = urllib.request.urlopen(req, context=ctx, timeout=30)

            html = resp.read().decode('utf-8', errors='ignore')

            return html

        except Exception as e:

            return "<error>" + str(e) + "</error>"



    def _extract_content(self, html, title):

        """从 HTML 提取正文内容"""

        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)

        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)

        html = re.sub(r'<nav[^>]*>.*?</nav>', '', html, flags=re.DOTALL)

        html = re.sub(r'<footer[^>]*>.*?</footer>', '', html, flags=re.DOTALL)

        html = re.sub(r'<header[^>]*>.*?</header>', '', html, flags=re.DOTALL)



        content = ''

        patterns = [

            r'<article[^>]*>(.*?)</article>',

            r'<div[^>]*class="[^"]*(?:content|article|post|main|text|body)[^"]*"[^>]*>(.*?)</div>',

            r'<div[^>]*id="[^"]*(?:content|article|post|main|text|body)[^"]*"[^>]*>(.*?)</div>',

        ]

        for pattern in patterns:

            match = re.search(pattern, html, re.DOTALL)

            if match:

                content = match.group(1)

                break



        if not content:

            paragraphs = re.findall(r'<p[^>]*>(.*?)</p>', html, re.DOTALL)

            content = '\n\n'.join(paragraphs)



        content = re.sub(r'<[^>]+>', '', content)

        content = re.sub(r'\s+', ' ', content).strip()



        author = ''

        author_patterns = [

            r'<meta[^>]*name="author"[^>]*content="([^"]+)"',

            r'作者[：:]\s*([^\s,，;；。]+)',

            r'作者[：:]\s*([^\s,，;；。]+)',

        ]

        for pat in author_patterns:

            m = re.search(pat, html, re.IGNORECASE)

            if m:

                author = m.group(1).strip()

                break



        publish_time = ''

        time_patterns = [

            r'<meta[^>]*name="pubdate"[^>]*content="([^"]+)"',

            r'<meta[^>]*name="publishdate"[^>]*content="([^"]+)"',

            r'发布时间[：:]\s*([^\s,，;；。]+)',

            r'\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*\d{1,2}:\d{2}',

        ]

        for pat in time_patterns:

            m = re.search(pat, html, re.IGNORECASE)

            if m:

                publish_time = m.group(0).strip()

                break



        images = re.findall(r'<img[^>]*src="([^"]+)"', html)

        images = [img for img in images if img.startswith('http')][:10]



        return {

            "content": content[:50000] if content else "[数据处理中]",

            "author": author,

            "publish_time": publish_time,

            "images": images,

        }



    def _execute_deep_collect(self, warehouse_id, title, url, keyword):

        """执行深度采集（后台线程）"""

        conn = get_connection()

        cursor = conn.cursor()



        cursor.execute(

            "INSERT INTO deep_collection_tasks (warehouse_id, status, progress, current_step, employee_name, started_at, log) "

            "VALUES (?, 'running', 10, '正在验证配置...', '采集专员', datetime('now'), ?)",

            (warehouse_id, json.dumps([{"time": time.strftime('%H:%M:%S'), "msg": "[数据处理中]"}]))

        )

        task_id = cursor.lastrowid

        conn.commit()

        conn.close()



        def run_task(tid, wid, ttl, u, kw):

            try:

                log_entries = [{"time": time.strftime('%H:%M:%S'), "msg": "[数据处理中]"}]

                conn2 = get_connection()

                cursor2 = conn2.cursor()



                log_entries.append({"time": time.strftime('%H:%M:%S'), "msg": "步骤1/3: 正在抓取网页 - " + u})

                cursor2.execute(

                    "UPDATE deep_collection_tasks SET progress=20, current_step='正在验证配置...', log=? WHERE id=?",

                    (json.dumps(log_entries, ensure_ascii=False), tid)

                )

                conn2.commit()



                html = self._fetch_url_content(u)



                if html.startswith('<error>'):

                    error_msg = html.replace('<error>', '').replace('</error>', '')

                    log_entries.append({"time": time.strftime('%H:%M:%S'), "msg": "抓取失败: " + error_msg})

                    cursor2.execute(

                        "UPDATE deep_collection_tasks SET status='failed', progress=0, log=?, completed_at=datetime('now') WHERE id=?",

                        (json.dumps(log_entries, ensure_ascii=False), tid)

                    )

                    conn2.commit()

                    conn2.close()

                    return



                log_entries.append({"time": time.strftime('%H:%M:%S'), "msg": "步骤2/3: 正在提取正文内容并分析..."})

                cursor2.execute(

                    "UPDATE deep_collection_tasks SET progress=50, current_step='正在验证配置...', log=? WHERE id=?",

                    (json.dumps(log_entries, ensure_ascii=False), tid)

                )

                conn2.commit()



                extracted = self._extract_content(html, ttl)



                log_entries.append({"time": time.strftime('%H:%M:%S'), "msg": "步骤3/3: 正在保存结果"})

                cursor2.execute(

                    "UPDATE deep_collection_tasks SET progress=80, current_step='正在验证配置...', log=? WHERE id=?",

                    (json.dumps(log_entries, ensure_ascii=False), tid)

                )

                conn2.commit()



                cursor2.execute(

                    "INSERT INTO deep_collection_data (task_id, warehouse_id, title, content, author, publish_time, source_url, images) "

                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",

                    (tid, wid, ttl, extracted['content'], extracted['author'],

                     extracted['publish_time'], u, json.dumps(extracted['images'], ensure_ascii=False))

                )

                # 同步保存到桌面 .txt 文件
                raw_text = re.sub(r"<[^>]+>", "", html)
                raw_text = re.sub(r"\s+", " ", raw_text).strip()[:10000]
                _save_deep_to_desktop(ttl, u, raw_text, extracted["author"], extracted["publish_time"])

                cursor2.execute(

                    "UPDATE data_warehouse SET deep_collected=1 WHERE id=?",

                    (wid,)

                )



                content_len = len(extracted['content'])

                log_entries.append({"time": time.strftime("%H:%M:%S"), "msg": "✅ 已保存到桌面文件"})

                cursor2.execute(

                    "UPDATE deep_collection_tasks SET status='completed', progress=100, current_step='完成', "

                    "log=?, result_summary='已保存到桌面文件', completed_at=datetime('now') WHERE id=?",

                    (json.dumps(log_entries, ensure_ascii=False), tid)

                )

                conn2.commit()

                conn2.close()



            except Exception as e:

                try:

                    log_entries.append({"time": time.strftime('%H:%M:%S'), "msg": "异常: " + str(e)})

                    conn3 = get_connection()

                    cursor3 = conn3.cursor()

                    cursor3.execute(

                        "UPDATE deep_collection_tasks SET status='failed', progress=0, log=?, completed_at=datetime('now') WHERE id=?",

                        (json.dumps(log_entries, ensure_ascii=False), tid)

                    )

                    conn3.commit()

                    conn3.close()

                except:

                    pass



        t = threading.Thread(target=run_task, args=(task_id, warehouse_id, title, url, keyword), daemon=True)

        t.start()

        return task_id



    def _deep_collect(self):

        """[数据处理中]"""

        record_id = self.get_argument("id", "")

        if not record_id:

            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute("SELECT * FROM data_warehouse WHERE id=?", (int(record_id),))

        record = cursor.fetchone()

        conn.close()



        if not record:

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))

            return



        title = record['title']

        url = record['url']

        keyword = record['keyword']



        if not url:

            self.write(json.dumps({"success": False, "message": "该记录URL为空，无法进行深度采集"}, ensure_ascii=False))

            return



        task_id = self._execute_deep_collect(int(record_id), title, url, keyword)



        self.write(json.dumps({

            "success": True,

            "message": "[数据处理中]",

            "task_id": task_id,

            "warehouse_id": int(record_id)

        }, ensure_ascii=False))



    def _deep_collect_batch(self):

        """[数据处理中]"""

        ids_json = self.get_argument("ids", "[]")

        try:

            ids = json.loads(ids_json)

        except json.JSONDecodeError:

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))

            return



        if not ids:

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()

        started_tasks = []

        for rid in ids:

            cursor.execute("SELECT * FROM data_warehouse WHERE id=?", (int(rid),))

            record = cursor.fetchone()

            if record and record['url']:

                task_id = self._execute_deep_collect(int(rid), record['title'], record['url'], record['keyword'])

                started_tasks.append({"id": int(rid), "task_id": task_id})

        conn.close()



        self.write(json.dumps({

            "success": True,

            "message": "已启动 " + str(len(started_tasks)) + " 条任务已启动",

            "tasks": started_tasks

        }, ensure_ascii=False))



    def _deep_collect_update(self):

        """[数据处理中]"""

        record_id = self.get_argument("id", "")

        if not record_id:

            self.write(json.dumps({"success": False, "message": "ID不能为空"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute("SELECT * FROM data_warehouse WHERE id=?", (int(record_id),))

        record = cursor.fetchone()



        if not record:

            conn.close()

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))

            return



        cursor.execute("UPDATE data_warehouse SET deep_collected=0 WHERE id=?", (int(record_id),))

        conn.commit()

        conn.close()



        task_id = self._execute_deep_collect(int(record_id), record['title'], record['url'], record['keyword'])



        self.write(json.dumps({

            "success": True,

            "message": "[数据处理中]",

            "task_id": task_id,

            "warehouse_id": int(record_id)

        }, ensure_ascii=False))



    def _get_deep_task(self):

        """[数据处理中]"""

        task_id = self.get_argument("task_id", "")

        warehouse_id = self.get_argument("warehouse_id", "")



        if not task_id and not warehouse_id:

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()



        if task_id:

            cursor.execute("SELECT * FROM deep_collection_tasks WHERE id=?", (int(task_id),))

        else:

            cursor.execute(

                "SELECT * FROM deep_collection_tasks WHERE warehouse_id=? ORDER BY id DESC LIMIT 1",

                (int(warehouse_id),)

            )



        task = cursor.fetchone()

        conn.close()



        if task:

            t = dict(task)

            try:

                t['log'] = json.loads(t['log']) if t['log'] else []

            except:

                t['log'] = [{"msg": str(t['log'] or '')}]

            self.write(json.dumps({"success": True, "task": t}, ensure_ascii=False))

        else:

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))



    def _get_deep_detail(self):

        """[数据处理中]"""

        warehouse_id = self.get_argument("warehouse_id", "")

        if not warehouse_id:

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))

            return



        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(

            "SELECT dcd.*, dct.status as task_status, dct.result_summary, dct.completed_at "

            "FROM deep_collection_data dcd "

            "LEFT JOIN deep_collection_tasks dct ON dcd.task_id = dct.id "

            "WHERE dcd.warehouse_id=? ORDER BY dcd.id DESC LIMIT 1",

            (int(warehouse_id),)

        )

        data = cursor.fetchone()

        conn.close()



        if data:

            d = dict(data)

            try:

                d['images'] = json.loads(d['images']) if d['images'] else []

            except:

                d['images'] = []

            self.write(json.dumps({"success": True, "data": d}, ensure_ascii=False))

        else:

            self.write(json.dumps({"success": False, "message": "[数据处理中]"}, ensure_ascii=False))





class DataWarehouseDetailHandler(BaseHandler):

    """获取单条数据详情"""



    def get(self):

        record_id = self.get_argument("id", "")

        if not record_id:

            self.set_status(400)

            return



        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute("SELECT * FROM data_warehouse WHERE id=?", (int(record_id),))

        record = cursor.fetchone()

        conn.close()



        if record:

            self.write(json.dumps({"success": True, "record": dict(record)}, ensure_ascii=False))

        else:

            self.write(json.dumps({"success": False, "message": "记录不存在"}, ensure_ascii=False))



class DataWarehouseSSEHandler(BaseHandler):

    """SSE 流式深度采集 - 实时进度推送"""



    async def post(self):

        if not self.require_admin():

            return



        record_id = self.get_argument("id", "")

        if not record_id:

            self.set_status(400)

            return



        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute("SELECT * FROM data_warehouse WHERE id=?", (int(record_id),))

        record = cursor.fetchone()

        conn.close()



        if not record:

            self.set_status(404)

            return



        self.set_header("Content-Type", "text/event-stream")

        self.set_header("Cache-Control", "no-cache")

        self.set_header("X-Accel-Buffering", "no")



        url = record["url"]

        title = record.get("title", "")

        keyword = record.get("keyword", "")



        def push_event(data):

            import json

            self.write(f"data: {json.dumps(data, ensure_ascii=False)}\n\n")

            self.flush()



        push_event({"type": "step", "step": 1, "name": "验证配置", "status": "done", "detail": f"目标: {title[:40]}"})

        push_event({"type": "step", "step": 2, "name": "抓取网页", "status": "running", "detail": "正在抓取..."})



        # Use crawl4ai from utils

        try:

            from utils.deep_collect import crawl_page

            crawl_result = crawl_page(url)

        except ImportError:

            push_event({"type": "error", "msg": "deep_collect 工具未就绪"})

            return



        if not crawl_result.get("success"):

            push_event({"type": "step", "step": 2, "name": "抓取网页", "status": "failed", "detail": crawl_result.get("error", "未知错误")})

            push_event({"type": "error", "msg": f"抓取失败: {crawl_result.get('error', '')}"})

            return



        push_event({"type": "step", "step": 2, "name": "抓取网页", "status": "done", "detail": f"抓取完成，{len(crawl_result['text'])} 字符"})



        # Get LLM model

        push_event({"type": "step", "step": 3, "name": "获取 AI 模型", "status": "running", "detail": ""})



        conn2 = get_connection()

        cursor2 = conn2.cursor()

        cursor2.execute("SELECT * FROM model_engines WHERE is_default=1 AND status=1 LIMIT 1")

        engine = cursor2.fetchone()

        conn2.close()



        if not engine:

            push_event({"type": "step", "step": 3, "name": "获取 AI 模型", "status": "failed", "detail": "未找到默认模型"})

            push_event({"type": "error", "msg": "未找到可用模型引擎，请先在模型引擎中配置"})

            return



        push_event({"type": "step", "step": 3, "name": "获取 AI 模型", "status": "done", "detail": engine["name"]})



        # LLM analysis

        push_event({"type": "step", "step": 4, "name": "AI 深度分析", "status": "running", "detail": "正在调用大模型分析..."})



        eng = dict(engine)

        crawled_title = crawl_result.get("title", title)

        page_text = crawl_result["text"][:8000]



        messages = [

            {"role": "system", "content": "你是专业的网页内容分析专家。"},

            {"role": "user", "content": f"请深度分析以下网页：\n\n**标题**: {crawled_title}\n**URL**: {url}\n\n**正文**:\n---\n{page_text}\n---\n\n请输出：## 内容概要 ## 关键要点 ## 标签 ## 可信度评估 ## 深度洞察"}

        ]



        try:

            from utils.deep_collect import call_llm

            llm_result = call_llm(eng, messages)

            push_event({"type": "step", "step": 4, "name": "AI 深度分析", "status": "done", "detail": f"分析完成，{len(llm_result)}字"})

        except Exception as e:

            push_event({"type": "step", "step": 4, "name": "AI 深度分析", "status": "failed", "detail": str(e)})

            push_event({"type": "error", "msg": f"LLM 分析失败: {str(e)}"})

            return



        # Save results

        push_event({"type": "step", "step": 5, "name": "保存结果", "status": "running", "detail": ""})

        import json

        deep_data = {

            "content": llm_result,

            "crawled_title": crawled_title,

            "crawled_text": crawl_result["text"][:5000],

            "crawled_url": url,

            "model_name": eng.get("name", eng.get("model_name", "")),

            "crawl_text_length": len(crawl_result["text"]),

        }

        conn3 = get_connection()

        cursor3 = conn3.cursor()

        cursor3.execute("UPDATE data_warehouse SET deep_collected=1, raw_data=? WHERE id=?", (json.dumps(deep_data, ensure_ascii=False), int(record_id)))

        conn3.commit()

        conn3.close()

        # 同步保存 LLM 分析结果到桌面 .txt 文件
        file_content = "## 抓取结果\n\n标题: " + crawled_title + "\nURL: " + url + "\n\n---\n\n" + crawl_result["text"][:3000] + "\n\n---\n\n## AI 分析报告\n\n" + llm_result
        _save_deep_to_desktop(crawled_title, url, file_content, eng.get("name", ""))

        push_event({"type": "step", "step": 5, "name": "保存结果", "status": "done", "detail": ""})



        # Final done

        push_event({

            "type": "done",

            "id": int(record_id),

            "content": llm_result,

            "crawled_title": crawled_title,

            "crawled_text": crawl_result["text"][:5000],

            "crawl_length": len(crawl_result["text"]),

        })

