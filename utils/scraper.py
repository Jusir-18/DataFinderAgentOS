"""网页抓取引擎 - 根据瞭望源规则发起 HTTP 请求并解析结果"""
import re
import urllib.request
import urllib.error
import html

def fetch_and_parse(request_config, keyword, page=0):
    url = request_config.get('url', '')
    headers = request_config.get('headers', {})
    source_name = request_config.get('source_name', '')
    if not url:
        return {'success': False, 'data': [], 'error': 'URL 为空'}
    clean_headers = {}
    skip_keys = {'host', 'accept-encoding', 'connection', 'content-length', 'sec-fetch-dest', 'sec-fetch-mode', 'sec-fetch-site', 'pragma', 'cache-control'}
    for k, v in headers.items():
        if k.lower() in skip_keys: continue
        try:
            clean_val = v.encode('ascii', errors='ignore').decode('ascii')
            if clean_val.strip(): clean_headers[k] = clean_val
        except: continue
    try:
        req = urllib.request.Request(url, headers=clean_headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_html = resp.read()
            charset = 'utf-8'
            ct = resp.headers.get('Content-Type', '')
            m = re.search(r'charset=([\w-]+)', ct)
            if m: charset = m.group(1)
            try: text = raw_html.decode(charset, errors='replace')
            except: text = raw_html.decode('utf-8', errors='replace')
        if '百度新闻' in source_name:
            data = _parse_baidu_news(text)
        else:
            data = _parse_generic(text)
        return {'success': True, 'data': data, 'error': ''}
    except urllib.error.HTTPError as e:
        return {'success': False, 'data': [], 'error': f'HTTP {e.code}: {e.reason}'}
    except urllib.error.URLError as e:
        return {'success': False, 'data': [], 'error': f'网络错误: {e.reason}'}
    except Exception as e:
        return {'success': False, 'data': [], 'error': f'采集异常: {str(e)}'}

def _parse_baidu_news(html_text):
    results = []
    all_links = re.findall(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', html_text, re.DOTALL)
    seen_urls = set()
    for url, title_raw in all_links:
        if url in seen_urls or 'baidu.com' in url or 'javascript:' in url or len(url) < 25: continue
        title = html.unescape(re.sub(r'<[^>]+>', '', title_raw).strip())
        if len(title) < 5 or len(title) > 200: continue
        seen_urls.add(url)
        source = ''
        summary = ''
        idx = html_text.find(url)
        if idx > 0:
            context = html_text[max(0, idx - 300):idx + 800]
            sm = re.search(r'(?:来源|作者|发布)[：:]\s*([^\s<]+)', context)
            if sm: source = sm.group(1)
            else:
                dm = re.match(r'https?://(?:www\\.)?([^/]+)', url)
                if dm: source = dm.group(1)
            tm = re.search(r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}:\d{2})', context)
            if tm: source = f'{source} 路 {tm.group(1)}'
            sm2 = re.search(r'(?:<p[^>]*>|<span[^>]*class="[^"]*content[^"]*"[^>]*>)(.*?)(?:</p>|</span>)', context, re.DOTALL)
            if sm2: summary = html.unescape(re.sub(r'<[^>]+>', '', sm2.group(1)).strip()[:200])
        results.append({'title': title, 'url': url, 'source': source, 'summary': summary})
        if len(results) >= 12: break
    return results

def _parse_generic(html_text):
    results = []
    links = re.findall(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', html_text, re.DOTALL)
    seen = set()
    for url, title_raw in links[:20]:
        if url in seen: continue
        title = html.unescape(re.sub(r'<[^>]+>', '', title_raw).strip())
        if len(title) > 3:
            seen.add(url)
            results.append({'title': title, 'url': url, 'source': '', 'summary': ''})
    return results
