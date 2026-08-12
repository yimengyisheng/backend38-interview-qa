#!/usr/bin/env python3
"""生成后端面试38讲静态阅读站点。
用法: python3 build_site.py
读取 data/index.json + data/articles/*.md → docs/
"""
import json, os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
ARTICLES = os.path.join(DATA, "articles")
DOCS = os.path.join(ROOT, "docs")

CSS = """
:root{
  --blue:#3A9BC2; --blue-bg:#E8F6FB; --green:#4CAF7D; --green-bg:#EBF8F0;
  --orange:#F08A4B; --orange-bg:#FFF3EA; --ink:#2D3748; --ink-soft:#5A6B7F; --line:#E6ECF2;
}
*{margin:0;padding:0;box-sizing:border-box;}
body{
  background:#F4F8FB; color:var(--ink);
  font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  line-height:1.7; padding:24px 16px 64px;
}
a{ color:var(--blue); text-decoration:none; }
a:hover{ text-decoration:underline; }
.page{ max-width:880px; margin:0 auto; }
/* header */
.header{
  display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap;
  padding:20px 28px; border-radius:16px;
  background:linear-gradient(100deg,var(--blue-bg),var(--green-bg) 60%,var(--orange-bg));
  border:2px solid var(--line); margin-bottom:24px;
}
.brand{ display:flex; align-items:center; gap:14px; }
.brand .logo{ font-size:36px; }
.brand h1{ font-size:24px; font-weight:700; letter-spacing:1px; }
.brand .sub{ font-size:13px; color:var(--ink-soft); margin-top:2px; }
.stats{ display:flex; gap:10px; flex-wrap:wrap; }
.stats span{ background:#fff; border:1.5px solid var(--line); border-radius:999px; padding:4px 14px; font-size:13px; font-weight:600; }
/* article */
.article{
  background:#fff; border:2px solid var(--line); border-radius:16px;
  padding:32px 40px; margin-bottom:20px;
}
.article h1{ font-size:26px; margin-bottom:20px; padding-bottom:14px; border-bottom:2px solid var(--line); }
.article h2{ font-size:20px; margin:28px 0 12px; padding-left:12px; border-left:4px solid var(--green); }
.article h3{ font-size:17px; margin:22px 0 10px; color:var(--blue); }
.article p{ font-size:16px; margin-bottom:14px; }
.article ul, .article ol{ margin:14px 0 14px 24px; }
.article li{ font-size:16px; margin-bottom:6px; }
.article code{ background:var(--blue-bg); border-radius:4px; padding:2px 6px; font-size:15px; }
.article pre{ background:#1e293b; color:#e2e8f0; border-radius:8px; padding:16px 20px; overflow-x:auto; margin:14px 0; font-size:14px; line-height:1.6; }
.article pre code{ background:none; color:inherit; padding:0; }
.article blockquote{ border-left:4px solid var(--orange); background:var(--orange-bg); padding:12px 18px; margin:14px 0; border-radius:0 8px 8px 0; }
.article blockquote p{ margin-bottom:0; }
.article strong{ color:var(--ink); }
.article hr{ border:none; border-top:2px dashed var(--line); margin:28px 0; }
/* nav */
.nav{ display:flex; justify-content:space-between; gap:12px; margin-top:24px; flex-wrap:wrap; }
.nav a{ background:#fff; border:1.5px solid var(--line); border-radius:10px; padding:8px 16px; font-size:14px; font-weight:600; }
/* index cards */
.section h2{ font-size:20px; font-weight:700; margin:28px 0 14px; display:flex; align-items:center; gap:8px; }
.cards{ display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px; }
.card{ background:#fff; border:1.5px solid var(--line); border-radius:12px; padding:14px 16px; transition:box-shadow .15s,transform .15s; }
.card:hover{ box-shadow:0 4px 16x rgba(58,155,194,.15); transform:translateY(-2px); }
.card .no{ display:inline-block; background:var(--blue); color:#fff; border-radius:6px; font-size:12px; font-weight:700; padding:1px 8px; margin-bottom:6px; }
.card .t{ font-size:14px; font-weight:600; line-height:1.4; color:var(--ink); }
footer{ text-align:center; color:var(--ink-soft); font-size:12px; margin-top:36px; }
@media(max-width:640px){
  .article{ padding:20px 18px; }
  .article h1{ font-size:22px; }
}
"""

def slugify(text):
    return re.sub(r'[^\w一-鿿]+', '-', text).strip('-').lower()

def md_to_html(md):
    # basic markdown to html
    lines = md.split('\n')
    out = []
    in_code = False
    for line in lines:
        if line.startswith('```'):
            if in_code:
                out.append('</code></pre>')
                in_code = False
            else:
                lang = line[3:].strip()
                out.append(f'<pre><code class="language-{lang}">' if lang else '<pre><code>')
                in_code = True
            continue
        if in_code:
            out.append(line.replace('<', '&lt;').replace('>', '&gt;'))
            continue
        # heading
        if line.startswith('# '):
            out.append(f'<h1>{line[2:]}</h1>')
            continue
        elif line.startswith('## '):
            out.append(f'<h2>{line[3:]}</h2>')
            continue
        elif line.startswith('### '):
            out.append(f'<h3>{line[4:]}</h3>')
            continue
        elif line.startswith('#### '):
            out.append(f'<h3>{line[5:]}</h3>')
            continue
        # list item
        if line.startswith('- '):
            out.append(f'<li>{line[2:]}</li>')
            continue
        # blockquote
        if line.startswith('> '):
            out.append(f'<blockquote><p>{line[2:]}</p></blockquote>')
            continue
        # empty line
        if not line.strip():
            out.append('')
            continue
        # paragraph with inline
        line = line.replace('**', '<strong>', 1)
        while '**' in line:
            line = line.replace('**', '</strong>', 1)
            if '**' in line:
                line = line.replace('**', '<strong>', 1)
        line = line.replace('`', '<code>', 1)
        while '`' in line and line.count('`') > 1:
            line = line.replace('`', '</code>', 1)
            if '`' in line:
                line = line.replace('`', '<code>', 1)
        out.append(f'<p>{line}</p>')
    return '\n'.join(out)

def build():
    idx = json.load(open(os.path.join(DATA, "index.json"), encoding="utf-8"))
    os.makedirs(DOCS, exist_ok=True)

    # build each article page
    nums = [a["num"] for a in idx["articles"]]
    for a in idx["articles"]:
        md = open(os.path.join(ARTICLES, f"{a['slug']}.md"), encoding="utf-8").read()
        content = md_to_html(md)
        num_int = int(a["num"])
        prev_num = f"{num_int - 1:02d}" if num_int > 1 else None
        next_num = f"{num_int + 1:02d}" if num_int < len(idx["articles"]) else None
        prev_link = f'<a href="article-{prev_num}.html">← 上一篇</a>' if prev_num else '<span></span>'
        next_link = f'<a href="article-{next_num}.html">下一篇 →</a>' if next_num else '<span></span>'
        html_out = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{a['title']} · 《后端技术面试38讲》康奈尔笔记</title>
<style>{CSS}</style></head><body><div class="page">
<div class="header">
  <div class="brand"><div class="logo">📝</div>
    <div><h1>《后端技术面试38讲》康奈尔笔记</h1><div class="sub">后端技术面试核心知识</div></div>
  </div>
  <div class="stats"><span>共 {len(idx['articles'])} 篇</span></div>
</div>
<div class="article">
{content}
</div>
<div class="nav">
  {prev_link}
  <a href="index.html">🏠 目录</a>
  {next_link}
</div>
</div></body></html>"""
        with open(os.path.join(DOCS, f"article-{a['num']}.html"), "w", encoding="utf-8") as f:
            f.write(html_out)

    # build index page
    cards = "".join(f'<a class="card" href="article-{a["num"]}.html"><span class="no">{(int(a["num"])):02d}</span><div class="t">{a["title"]}</div></a>' for a in idx["articles"])
    index_html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>《后端技术面试38讲》康奈尔笔记 · 目录</title>
<style>{CSS}</style></head><body><div class="page">
<div class="header">
  <div class="brand"><div class="logo">📝</div>
    <div><h1>《后端技术面试38讲》康奈尔笔记</h1><div class="sub">后端技术面试核心知识</div></div>
  </div>
  <div class="stats"><span>{len(idx['articles'])} 篇</span><span>在线阅读</span></div>
</div>
<div class="section"><h2>📚 全部文章</h2><div class="cards">{cards}</div></div>
<footer>本仓库为个人学习整理 · 版权归原作者所有 · CC BY-NC 4.0</footer>
</div></body></html>"""
    with open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)
    print(f"OK: {len(idx['articles'])} articles + index.html → {DOCS}")

if __name__ == "__main__":
    build()
