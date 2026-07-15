import json
import re
import ssl
import urllib.request
from urllib.parse import quote
from handlers.auth import BaseHandler
from models.permission import get_connection


def parse_baidu_news(html):
    """解析百度新闻搜索结果HTML，提取新闻列表"""
    results = []
    
    # 使用正则提取新闻条目 - 百度新闻搜索结果通常包含在特定的div结构中
    # 提取标题和链接
    title_pattern = re.compile(
        r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>',
        re.DOTALL
    )
    
    # 更精确的百度新闻解析：查找包含新闻信息的div块
    # 百度新闻结果通常在 class 包含 "result" 或 "c-container" 的 div 中
    news_blocks = re.findall(
        r'<div[^>]*class="[^"]*(?:result|c-container)[^"]*"[^>]*>(.*?)</div>\s*(?=<div[^>]*class="[^"]*(?:result|c-container)|$)',
        html, re.DOTALL
    )
    
    if not news_blocks:
        # 备用：尝试提取所有可能包含标题的链接
        # 查找新闻标题链接模式
        link_matches = re.findall(
            r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>',
            html, re.DOTALL
        )
        for href, title_text in link_matches:
            title_clean = re.sub(r'<[^>]+>', '', title_text).strip()
            if title_clean and len(title_clean) > 5 and 'baidu.com' not in href:
                results.append({
                    "title": title_clean,
                    "url": href,
                    "summary": "",
                    "source": ""
                })
    else:
        for block in news_blocks:
            # 提取标题链接
            link_match = re.search(
                r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>',
                block, re.DOTALL
            )
            if not link_match:
                continue
            
            href = link_match.group(1)
            title_text = link_match.group(2)
            title_clean = re.sub(r'<[^>]+>', '', title_text).strip()
            
            if not title_clean or len(title_clean) < 5:
                continue
            
            # 提取摘要
            summary = ""
            summary_match = re.search(
                r'<span[^>]*class="[^"]*(?:content|abstract|summary)[^"]*"[^>]*>(.*?)</span>',
                block, re.DOTALL
            )
            if summary_match:
                summary = re.sub(r'<[^>]+>', '', summary_match.group(1)).strip()
            else:
                # 尝试提取任意较长的文本段落作为摘要
                texts = re.findall(r'>([^<>{20,}])<', block)
                for t in texts:
                    t = t.strip()
                    if len(t) > 20 and t != title_clean:
                        summary = t
                        break
            
            # 提取来源
            source = ""
            source_match = re.search(
                r'<span[^>]*class="[^"]*(?:source|author|site)[^"]*"[^>]*>(.*?)</span>',
                block, re.DOTALL
            )
            if source_match:
                source = re.sub(r'<[^>]+>', '', source_match.group(1)).strip()
            
            results.append({
                "title": title_clean,
                "url": href,
                "summary": summary[:200] if summary else "",
                "source": source
            })
    
    # 如果仍然没有结果，尝试更宽泛的提取
    if not results:
        general_pattern = re.compile(
            r'<h3[^>]*>\s*<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>\s*</h3>',
            re.DOTALL
        )
        for href, title_text in general_pattern.findall(html):
            title_clean = re.sub(r'<[^>]+>', '', title_text).strip()
            if title_clean and len(title_clean) > 5:
                results.append({
                    "title": title_clean,
                    "url": href,
                    "summary": "",
                    "source": ""
                })
    
    return results[:12]  # 最多返回12条


class WatchHandler(BaseHandler):
    """瞭望采集主页面"""

    def get(self):
        if not self.require_admin():
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM watch_sources ORDER BY id")
        sources = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # 构建JS安全的源数据JSON
        sources_js = []
        for s in sources:
            sources_js.append({
                "id": s['id'],
                "name": s['name'],
                "headers": s['headers'] or '{}'
            })

        self.render(
            "watch_manage.html",
            sources=sources,
            sources_json=json.dumps(sources_js, ensure_ascii=False),
            xsrf_token=self.xsrf_token
        )


class WatchCollectHandler(BaseHandler):
    """采集数据API"""

    def post(self):
        if not self.require_admin():
            return

        keyword = self.get_argument("keyword", "")
        page_num = int(self.get_argument("page_num", "0"))
        source_ids = self.get_argument("source_ids", "")
        # 支持每个源独立的pn参数（JSON格式：{"source_id": pn_value}）
        source_pns_str = self.get_argument("source_pns", "{}")
        try:
            source_pns = json.loads(source_pns_str)
        except:
            source_pns = {}

        if not keyword:
            self.write(json.dumps({"success": False, "message": "请输入搜索关键词"}, ensure_ascii=False))
            return

        if not source_ids:
            self.write(json.dumps({"success": False, "message": "请选择采集源"}, ensure_ascii=False))
            return

        source_id_list = [int(sid) for sid in source_ids.split(",") if sid.strip()]

        conn = get_connection()
        cursor = conn.cursor()

        all_results = []
        for source_id in source_id_list:
            cursor.execute("SELECT * FROM watch_sources WHERE id=? AND status=1", (source_id,))
            source = cursor.fetchone()
            if not source:
                continue

            try:
                url_template = source['url']
                encoded_keyword = quote(keyword)
                # 每个源使用自己独立配置的pn值
                pn_val = source_pns.get(str(source_id), page_num)
                url = url_template.replace("{keyword}", encoded_keyword).replace("{pn}", str(pn_val))
                headers = json.loads(source['headers']) if source['headers'] else {}
                # 移除 Accept-Encoding 避免百度返回gzip压缩内容导致乱码
                headers = {k: v for k, v in headers.items() if k.lower() != 'accept-encoding'}
                # 移除 Host（urllib会自动设置）
                headers.pop('Host', None)

                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE

                req = urllib.request.Request(url, headers=headers)
                resp = urllib.request.urlopen(req, context=ctx, timeout=15)
                content = resp.read().decode('utf-8', errors='ignore')

                # 解析新闻数据
                news_items = parse_baidu_news(content)

                # 保存采集记录
                result_json = json.dumps(news_items, ensure_ascii=False)
                cursor.execute(
                    "INSERT INTO watch_records (source_id, keyword, page_num, result_data, status) VALUES (?, ?, ?, ?, ?)",
                    (source_id, keyword, page_num, result_json, "success")
                )

                for item in news_items:
                    item["source_name"] = source['name']
                all_results.extend(news_items)

            except Exception as e:
                cursor.execute(
                    "INSERT INTO watch_records (source_id, keyword, page_num, result_data, status) VALUES (?, ?, ?, ?, ?)",
                    (source_id, keyword, page_num, json.dumps({"error": str(e)}), "failed")
                )
                continue

        conn.commit()
        conn.close()

        self.write(json.dumps({
            "success": True,
            "message": f"采集完成，共获取 {len(all_results)} 条结果",
            "results": all_results,
            "total": len(all_results)
        }, ensure_ascii=False))


class WatchResultsHandler(BaseHandler):
    """获取采集记录列表（分页）"""

    def get(self):
        if not self.require_admin():
            return

        page = int(self.get_argument("page", "1"))
        page_size = 12
        keyword = self.get_argument("keyword", "")
        offset = (page - 1) * page_size

        conn = get_connection()
        cursor = conn.cursor()

        if keyword:
            cursor.execute(
                "SELECT COUNT(*) FROM watch_records WHERE keyword LIKE ?",
                (f"%{keyword}%",)
            )
        else:
            cursor.execute("SELECT COUNT(*) FROM watch_records")
        total = cursor.fetchone()[0]

        if keyword:
            cursor.execute(
                """SELECT wr.*, ws.name as source_name FROM watch_records wr 
                   LEFT JOIN watch_sources ws ON wr.source_id = ws.id 
                   WHERE wr.keyword LIKE ? ORDER BY wr.id DESC LIMIT ? OFFSET ?""",
                (f"%{keyword}%", page_size, offset)
            )
        else:
            cursor.execute(
                """SELECT wr.*, ws.name as source_name FROM watch_records wr 
                   LEFT JOIN watch_sources ws ON wr.source_id = ws.id 
                   ORDER BY wr.id DESC LIMIT ? OFFSET ?""",
                (page_size, offset)
            )
        records = []
        for row in cursor.fetchall():
            record = dict(row)
            if record['result_data']:
                try:
                    record['result_data'] = json.loads(record['result_data'])
                except:
                    pass
            records.append(record)
        conn.close()

        total_pages = (total + page_size - 1) // page_size

        self.write(json.dumps({
            "success": True,
            "records": records,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages
        }, ensure_ascii=False))
