"""构建纯静态 HTML。从 posts.json 和 docs/media/ 生成首页与 Atom 订阅。"""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import re
import shutil
from string import Template
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CNAME = ROOT/'docs/CNAME'
ORIGIN = 'https://liguwe.site/' if CNAME.is_file() and CNAME.read_text().strip() == 'liguwe.site' else 'https://liguwe.github.io/'
TZ = timezone(timedelta(hours=8))
LAYOUT = Template((ROOT/'layout.html').read_text(encoding='utf8'))
EMPTY = '''<div class="empty">
<svg width="70" height="52" viewBox="0 0 70 52" aria-hidden="true">
<path d="M6 44h57" stroke-dasharray="2 5"/>
<path d="m23 38 5-17 14-8 7 7-8 14zm5-17 13 13m-18 4 8-8M42 13l8-8q3-3 7 1t-1 7l-7 7"/>
<circle cx="33" cy="28" r="2.5"/></svg>
<p>还没有公开的想法</p></div>'''


def styled_text(content, styles):
    """只生成已知格式，笔记内容始终按纯文本转义。"""
    if not isinstance(styles, list):
        raise ValueError('正文样式必须是数组')
    marks = {}
    for start, end, tag in styles:
        if (tag not in ('strong', 'mark', 'u') or type(start) is not int or type(end) is not int
                or not 0 <= start < end <= len(content)):
            raise ValueError('正文样式或范围无效')
        marks.setdefault(start, []).append((tag, True))
        marks.setdefault(end, []).append((tag, False))
    parts, active = [], []
    previous = 0
    for pos in sorted(set(marks) | {len(content)}):
        parts.append(escape(content[previous:pos]))
        before = active.copy()
        for tag, opening in marks.get(pos, []):
            if opening:
                active.append(tag)
            else:
                active.remove(tag)
        shared = 0
        for a, b in zip(before, active):
            if a != b:
                break
            shared += 1
        parts.extend(f'</{tag}>' for tag in reversed(before[shared:]))
        parts.extend(f'<{tag}>' for tag in active[shared:])
        previous = pos
    return ''.join(parts).replace('\n', '<br>')


class Post:
    def __init__(self, row):
        if not isinstance(row, dict) or set(row) - {'styles'} != {'id', 'created_at', 'content', 'tags', 'images'}:
            raise ValueError('公开稿字段必须为 id、created_at、content、tags、images')
        self.slug = row['id']
        self.date = datetime.fromisoformat(row['created_at'].replace('Z', '+00:00'))
        if not self.date.tzinfo:
            raise ValueError('创建时间必须带时区')
        self.date = self.date.astimezone(TZ)
        if not re.fullmatch(r'[0-9]{8}-[0-9]{6}(?:-[a-z0-9-]+)?', self.slug) or not self.slug.startswith(self.date.strftime('%Y%m%d-%H%M%S')):
            raise ValueError('公开编号必须与北京时间一致')
        self.anchor = 't' + self.slug
        self.url = ORIGIN + '#' + self.anchor
        self.year = str(self.date.year)
        self.tags = row['tags']
        images = row['images']
        if not isinstance(self.tags, list) or not all(isinstance(t, str) and t.strip() and
                not t.startswith('#') and t != 'liguwe.site' for t in self.tags):
            raise ValueError('仅允许公开内容标签')
        if len(set(self.tags)) != len(self.tags) or not isinstance(images, list):
            raise ValueError('标签重复或图片列表无效')
        content = row['content'].replace('\r\n', '\n').strip()
        if not content and not images:
            raise ValueError('笔记正文和图片不能同时为空')
        if re.search(r'#liguwe\.site\b|flomoapp\.com|flomo://|[\x00-\x08\x0b-\x0c\x0e-\x1f]', content, re.I):
            raise ValueError('正文含控制标签、内部地址或非法字符')
        self.text = ' '.join(content.split()) or '图片'
        formatted = styled_text(content, row.get('styles', []))
        parts = [f'<p>{formatted}</p>'] if content else []
        thumbnails = []
        feed = parts.copy()
        for url in images:
            if not isinstance(url, str) or not re.fullmatch(r'/media/' + self.slug + r'/[a-z0-9_-]+\.webp', url):
                raise ValueError('图片必须存放在本条笔记的 media 目录中')
            path = ROOT / 'docs' / url.lstrip('/')
            if not path.is_file() or path.resolve() != path:
                raise ValueError(f'图片缺失或路径异常 {url}')
            feed.append(f'<img src="{url}" alt="" loading="lazy" decoding="async">')
            thumb = url.removesuffix('.webp') + '-thumb.webp'
            small = ROOT / 'docs' / thumb.lstrip('/')
            if not small.is_file() or small.resolve() != small:
                thumb = url
            thumbnails.append(f'<img src="{thumb}" data-full="{url}" alt="" loading="lazy" decoding="async">')
        if thumbnails:
            parts.append('<div class="gallery">' + ''.join(thumbnails) + '</div>')
        self.html = '\n'.join(parts)
        self.feed_html = '\n'.join(feed)

    def render(self):
        tags = ''.join(f'<button class="tag" data-tag="{escape(t)}">#{escape(t)}</button>' for t in self.tags)
        return f'''<article data-year="{self.year}" id="{self.anchor}">
<div class="meta"><time datetime="{self.date.isoformat()}">{self.date:%Y.%m.%d &nbsp; %H:%M}</time>
<button class="copy" data-url="{self.url}" aria-label="复制链接" title="复制链接"><svg><use href="#link"/></svg></button></div>
<div class="body">{self.html}</div>
{f'<div class="tags">{tags}</div>' if tags else ''}</article>'''


def filter_button(kind, label, count):
    label = escape(label)
    attr = 'data-reset' if kind == 'all' else f'data-{kind}="{label}"'
    if kind == 'all' and not count:
        attr += ' class="current" aria-pressed="true" disabled'
    return (f'<button {attr}><svg width="16" height="16" aria-hidden="true"><use href="#filter-{kind}"/></svg>'
            f'{label}<span class="count" aria-hidden="true">{count}</span></button>')


def build(out):
    rows = json.loads((ROOT / 'posts.json').read_text(encoding='utf8'))
    if not isinstance(rows, list):
        raise ValueError('posts.json 须为数组')
    posts = sorted((Post(row) for row in rows), key=lambda post: post.slug, reverse=True)
    if len({post.slug for post in posts}) != len(posts):
        raise ValueError('公开编号重复')
    years = Counter(p.year for p in posts)
    tags = Counter(t for p in posts for t in p.tags)
    filters = filter_button('all', '全部想法', len(posts))
    if years:
        filters += '<h2>年份</h2>' + ''.join(filter_button('year', y, n) for y, n in years.items())
    if tags:
        filters += '<h2>标签</h2>' + ''.join(filter_button('tag', t, n) for t, n in tags.items())
    mode = 'home populated' if posts else 'home'
    cards = '\n'.join(p.render() for p in posts) or EMPTY
    main = f'''
<aside aria-label="筛选想法">{filters}</aside>
<section class="stream">
<div id="none" hidden>没有匹配的想法。<button data-reset>查看全部</button></div>
{cards}
</section>'''
    (out/'index.html').write_text(LAYOUT.substitute(url=ORIGIN, mode=mode, main=main), encoding='utf8')
    atom = ['<?xml version="1.0" encoding="utf-8"?>',
            f'<feed xmlns="http://www.w3.org/2005/Atom"><title>李广卫 · liguwe.site</title><id>{ORIGIN}</id>',
            f'<link href="{ORIGIN}"/><link href="{ORIGIN}feed.xml" rel="self"/><author><name>李广卫</name></author>',
            f'<updated>{(posts[0].date if posts else datetime(2026,12,30,10,41,tzinfo=TZ)).isoformat()}</updated>']
    for post in posts:
        atom.append(f'<entry><title>{escape(post.text[:48])}</title><id>{post.url}</id><link href="{post.url}"/>'
                    f'<updated>{post.date.isoformat()}</updated><content type="html" xml:base="{ORIGIN}">{escape(post.feed_html)}</content></entry>')
    (out/'feed.xml').write_text('\n'.join(atom+['</feed>\n']), encoding='utf8')
    print(f'已生成 {len(posts)} 条想法', flush=True)


def main():
    os.chdir(ROOT)
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command', required=True)
    sub.add_parser('build', help='从公开稿构建首页和订阅')
    preview = sub.add_parser('preview', help='在本机检查网站排版')
    preview.add_argument('--port', type=int, default=7001)
    args = cli.parse_args()
    if args.command == 'build':
        build(Path('docs'))
    else:
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name in ('assets','media'):
                if (Path('docs')/name).exists():
                    shutil.copytree(Path('docs')/name, out/name)
            build(out)
            def handler(*a, **kw):
                return SimpleHTTPRequestHandler(*a, directory=tmp, **kw)
            with ThreadingHTTPServer(('127.0.0.1', args.port), handler) as server:
                print(f'http://127.0.0.1:{server.server_port}/', flush=True)
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass


if __name__ == '__main__':
    main()
