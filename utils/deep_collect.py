"""深度采集引擎 - 基于 crawl4ai 抓取网页 + LLM 分析"""
import json
import urllib.request
import asyncio
import re
import html as html_mod

def crawl_page_urllib(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/135.0.0.0 Safari/537.36'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
        charset = 'utf-8'
        ct = resp.headers.get('Content-Type', '')
        m = re.search(r'charset=([\w-]+)', ct)
        if m: charset = m.group(1)
        try: html_text = raw.decode(charset, errors='replace')
        except: html_text = raw.decode('utf-8', errors='replace')
    except Exception as e:
        return {'success': False, 'error': str(e), 'title': '', 'text': '', 'html': ''}
    title = ''
    tm = re.search(r'<title[^>]*>(.*?)</title>', html_text, re.I | re.DOTALL)
    if tm: title = html_mod.unescape(re.sub(r'<[^>]+>', '', tm.group(1)).strip())
    if not title:
        og = re.search(r'<meta\s+property="og:title"\s+content="([^"]+)"', html_text, re.I)
        if og: title = og.group(1)
    if not title:
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', html_text, re.I | re.DOTALL)
        if h1: title = html_mod.unescape(re.sub(r'<[^>]+>', '', h1.group(1)).strip())
    for tag in ['script', 'style', 'nav', 'footer', 'header', 'aside', 'noscript']:
        html_text = re.sub(rf'<{tag}[^>]*>.*?</{tag}>', '', html_text, flags=re.I | re.DOTALL)
    text = re.sub(r'<[^>]+>', ' ', html_text)
    text = re.sub(r'\s+', ' ', text).strip()[:15000]
    return {'success': True, 'title': title, 'text': text, 'html': ''}

def crawl_page(url):
    try:
        from crawl4ai import AsyncWebCrawler
        async def _crawl():
            async with AsyncWebCrawler() as crawler:
                result = await crawler.arun(url=url)
                title = ''
                md = result.markdown or ''
                txt = result.text or ''
                if result.metadata:
                    title = (result.metadata.get('title') or result.metadata.get('og:title') or result.metadata.get('page_title') or '')
                if not title and md:
                    m = re.match(r'^#\s+(.+)$', md.strip(), re.MULTILINE)
                    if m: title = m.group(1).strip()
                if not title and txt:
                    title = txt.strip()[:80]
                text = (md or txt)[:15000]
                return {'success': True, 'title': title, 'text': text, 'html': result.html or ''}
        return asyncio.run(_crawl())
    except Exception as e:
        try:
            result = crawl_page_urllib(url)
            if result['success']: return result
        except: pass
        return {'success': False, 'error': str(e), 'title': '', 'text': '', 'html': ''}

def call_llm(engine, messages):
    url = engine['api_base'].rstrip('/') + '/chat/completions'
    body = json.dumps({
        'model': engine['model_name'],
        'messages': messages,
        'temperature': engine.get('temperature', 0.3),
        'max_tokens': engine.get('max_tokens', 4096),
    }).encode('utf-8')
    headers = {'Content-Type': 'application/json', 'Authorization': f'Bearer {engine["api_key"]}'}
    req = urllib.request.Request(url, data=body, headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    return data.get('choices', [{}])[0].get('message', {}).get('content', '')
def execute_deep_collect(item, worker):
    from models.db import get_connection
    steps = [
        {'step': 1, 'name': '抓取网页', 'status': 'pending'},
        {'step': 2, 'name': '获取 AI 模型', 'status': 'pending'},
        {'step': 3, 'name': 'LLM 深度分析', 'status': 'pending'},
    ]
    url = item.get('url', '')
    if not url: return {'success': False, 'error': '数据缺少 URL', 'steps': steps}
    steps[0]['status'] = 'running'
    crawl_result = crawl_page(url)
    if not crawl_result['success']:
        steps[0]['status'] = 'failed'
        return {'success': False, 'error': crawl_result['error'], 'steps': steps}
    steps[0]['status'] = 'done'
    steps[0]['detail'] = f'抓取 {len(crawl_result["text"])} 字符'
    steps[1]['status'] = 'running'
    from handlers.model_engine import ModelEngineHandler
    engine = None
    if worker.get('model_id'):
        conn = get_connection()
        eng = conn.execute('SELECT * FROM model_engines WHERE id=?', (worker['model_id'],)).fetchone()
        conn.close()
        if eng: engine = dict(eng)
    if not engine:
        conn = get_connection()
        eng = conn.execute("SELECT * FROM model_engines WHERE is_default=1 AND status=1 LIMIT 1").fetchone()
        conn.close()
        if eng: engine = dict(eng)
    if not engine:
        steps[1]['status'] = 'failed'
        return {'success': False, 'error': '未找到可用模型', 'steps': steps}
    steps[1]['status'] = 'done'
    steps[1]['detail'] = engine.get('name', engine.get('model_name', ''))
    steps[2]['status'] = 'running'
    sys_prompt = worker.get('system_prompt', '').strip() or '你是专业的网页内容分析专家。'
    page_text = crawl_result['text'][:8000]
    page_title = crawl_result.get('title') or item.get('title', '')
    user_prompt = f'请深度分析以下网页：\n\n**标题**: {page_title}\n**URL**: {url}\n\n**正文**:\n---\n{page_text}\n---\n\n请输出：## 内容概要 ## 关键要点 ## 标签 ## 可信度评估 ## 深度洞察'
    try:
        messages = [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': user_prompt}]
        llm_result = call_llm(engine, messages)
        steps[2]['status'] = 'done'
        steps[2]['detail'] = f'分析完成，{len(llm_result)}字'
    except Exception as e:
        steps[2]['status'] = 'failed'
        return {'success': False, 'error': f'LLM 分析失败: {str(e)}', 'steps': steps}
    return {
        'success': True,
        'content': llm_result,
        'crawled_title': page_title,
        'crawled_text': crawl_result['text'],
        'crawled_url': url,
        'steps': steps,
        'worker_name': worker.get('name', ''),
        'model_name': engine.get('name', engine.get('model_name', '')),
        'crawl_text_length': len(crawl_result['text']),
    }
