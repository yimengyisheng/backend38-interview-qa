#!/usr/bin/env python3
"""从后端面试38讲 epub 提取 Markdown。
用法: python3 extract.py <epub路径> <输出目录>

处理逻辑：
- 跳过书名页（navPoint playOrder=1）
- 保持原书章节顺序
- 按出现顺序编号 01, 02, 03...
- 原标题有"XX丨"数字前缀的，去掉前缀只保留名称
"""
import json, os, re, subprocess, sys

def epub_extract(epub, outdir):
    subprocess.run(["unzip", "-o", "-q", epub, "-d", outdir], check=True)
    return os.path.join(outdir, "OEBPS")

def html_to_md(html):
    # strip slate wrappers
    html = re.sub(r'<span[^>]*data-slate-[^>]*>', '', html)
    html = re.sub(r'</span>', '', html)
    
    # strip head section (title, styles, etc.)
    html = re.sub(r'<head>.*?</head>', '', html, flags=re.S)
    html = re.sub(r'<title>[^<]*</title>', '', html)
    
    # headings
    html = re.sub(r'<h1[^>]*>(.*?)</h1>', r'\n\n# \1\n\n', html, flags=re.S)
    html = re.sub(r'<h2[^>]*>(.*?)</h2>', r'\n\n## \1\n\n', html, flags=re.S)
    html = re.sub(r'<h3[^>]*>(.*?)</h3>', r'\n\n### \1\n\n', html, flags=re.S)
    html = re.sub(r'<h4[^>]*>(.*?)</h4>', r'\n\n#### \1\n\n', html, flags=re.S)
    
    # bold / code
    html = re.sub(r'<strong>(.*?)</strong>', r'**\1**', html, flags=re.S)
    html = re.sub(r'<b>(.*?)</b>', r'**\1**', html, flags=re.S)
    html = re.sub(r'<code>(.*?)</code>', r'`\1`', html, flags=re.S)
    
    # paragraphs
    html = re.sub(r'<p[^>]*>(.*?)</p>', r'\1\n\n', html, flags=re.S)
    
    # list items
    html = re.sub(r'<li[^>]*>(.*?)</li>', r'- \1\n', html, flags=re.S)
    
    # line breaks
    html = re.sub(r'<br\s*/?>', '\n', html)
    
    # strip remaining tags
    html = re.sub(r'<[^>]+>', '', html)
    
    # decode entities
    import html as htmllib
    html = htmllib.unescape(html)
    
    # collapse whitespace
    html = re.sub(r'\n{3,}', '\n\n', html)
    html = re.sub(r' {2,}', ' ', html)
    # strip empty list items (e.g. "- " with nothing after)
    html = re.sub(r'^- $', '', html, flags=re.M)
    # strip duplicate title if it appears twice (first is page header, second is h1)
    # keep only the last heading if the first line equals the second heading
    html = html.strip()
    return html

def parse_nav(ncx_path):
    ncx = open(ncx_path, encoding='utf-8').read()
    return re.findall(r'<navPoint[^>]*playOrder="(\d+)"[^>]*>.*?<text>([^<]+)</text>.*?<content src="([^"]+)"', ncx, re.S)

def main():
    epub = sys.argv[1]
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    tmp = "/tmp/epub_extract_backend38"
    os.makedirs(tmp, exist_ok=True)
    oebps = epub_extract(epub, tmp)
    
    nav = parse_nav(os.path.join(oebps, "toc.ncx"))
    text_dir = os.path.join(oebps, "Text")
    
    articles = []
    counter = 1
    for po, title, src in nav:
        if title == "101-后端技术面试38讲":  # 跳过书名页
            continue
        path = os.path.join(text_dir, src.split('/')[-1])
        if not os.path.exists(path):
            continue
        raw = open(path, encoding='utf-8').read()
        md = html_to_md(raw)
        
        # strip leading number prefix like "01丨", "01 |", "01丨", "01|"
        m = re.match(r'^\d+\s*[丨|]\s*(.+)$', title)
        name = m.group(1) if m else title
        
        num = f"{counter:02d}"
        counter += 1
        
        safe = re.sub(r'[^\w一-鿿]+', '-', name).strip('-').lower()
        slug = f"{num}-{safe}"
        articles.append({"num": num, "title": name, "slug": slug, "md": md})
    
    md_dir = os.path.join(out, "articles")
    os.makedirs(md_dir, exist_ok=True)
    for art in articles:
        # If md already starts with a heading, don't inject another one
        body = art["md"]
        if not body.startswith("# "):
            body = f"# {art['num']} {art['title']}\n\n{body}"
        with open(os.path.join(md_dir, f"{art['slug']}.md"), "w", encoding="utf-8") as f:
            f.write(body)
    
    idx = {
        "title": "101-后端技术面试38讲",
        "description": "后端技术面试核心知识：程序运行原理、数据结构、网络编程、数据库、设计模式、分布式架构、高可用、高并发、缓存、微服务、大数据、AI、区块链。",
        "articles": [{"num": a["num"], "title": a["title"], "slug": a["slug"]} for a in articles]
    }
    with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=2)
    
    print(f"OK: {len(articles)} 篇 → {md_dir}")

if __name__ == "__main__":
    main()
