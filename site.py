"""构建纯静态 HTML。只读取 thoughts 里的公开稿，草稿需显式指定。"""
import argparse
from datetime import datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import re
import shutil
import subprocess
from string import Template
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CNAME = ROOT/'docs/CNAME'
ORIGIN = 'https://liguwe.site/' if CNAME.is_file() and CNAME.read_text().strip() == 'liguwe.site' else 'https://liguwe.github.io/'
TZ = timezone(timedelta(hours=8))
LAYOUT = Template((ROOT/'layout.html').read_text(encoding='utf8'))
HERO = '''<section class="hero">
<div><h1>李广卫</h1><p>所见，所思，所想。</p></div>
<img src="assets/hills.svg" alt="">
</section>'''
SEARCH = '''<button id="find" title="搜索想法 (⌘ K)" aria-label="搜索想法"><svg><use href="#search"/></svg></button>'''
EMPTY = '''<div class="empty">
<svg width="70" height="52" viewBox="0 0 70 52" aria-hidden="true">
<path d="M6 44h57" stroke-dasharray="2 5"/>
<path d="m23 38 5-17 14-8 7 7-8 14zm5-17 13 13m-18 4 8-8M42 13l8-8q3-3 7 1t-1 7l-7 7"/>
<circle cx="33" cy="28" r="2.5"/></svg>
<p>还没有公开的想法</p></div>'''


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data.strip())


class Thought:
    def __init__(self, path):
        self.slug = path.stem
        if not re.fullmatch(r'\d{8}-\d{6}(-[a-z0-9-]+)?', self.slug):
            raise ValueError(f'文件名应为 YYYYMMDD-HHMMSS.html，可附加英文短名。请检查 {path}')
        self.date = datetime.strptime(self.slug[:15], '%Y%m%d-%H%M%S').replace(tzinfo=TZ)
        self.url = ORIGIN + 'p/' + self.slug + '/'
        content = path.read_text(encoding='utf8').strip()
        meta = re.match(r'<!--\s*tags:(.*?)-->', content)
        self.tags = list(dict.fromkeys(meta[1].split())) if meta else []
        self.html = content[meta.end():].strip() if meta else content
        if not self.html or self.html == '<p></p>':
            raise ValueError(f'{path} 还没写内容')
        parser = Text()
        parser.feed(self.html)
        self.text = ' '.join(filter(None, parser.parts)) or '图片或影音'
        self.year = str(self.date.year)

    def render(self, single=False):
        href = './' if single else f'p/{self.slug}/'
        tags = ''.join(f'<button class="tag" data-tag="{escape(t)}">#{escape(t)}</button>' for t in self.tags)
        return f'''<article data-year="{self.year}" id="t{self.slug}">
<div class="meta"><a href="{href}"><time datetime="{self.date.isoformat()}">{self.date:%Y.%m.%d &nbsp; %H:%M}</time></a>
<button class="copy" data-url="{self.url}" aria-label="复制链接" title="复制链接"><svg><use href="#link"/></svg></button></div>
<div class="body">{self.html}</div>
{f'<div class="tags">{tags}</div>' if tags else ''}</article>'''


def build(out, draft=None):
    public = list((ROOT/'thoughts').glob('*.html'))
    if draft:
        if draft.stem in {p.stem for p in public}:
            raise ValueError('草稿与已发布记录重名')
        public.append(draft)
    posts = [Thought(p) for p in sorted(public, key=lambda p: p.stem, reverse=True)]
    now = datetime.now(TZ)
    common = dict(year=now.year, base='', title='李广卫 · liguwe.site',
                  description='李广卫的所见、所思、所想。', url=ORIGIN, hero=HERO,
                  mode='home', main=EMPTY, search='')
    if posts:
        years = list(dict.fromkeys(p.year for p in posts))
        tags = list(dict.fromkeys(t for p in posts for t in p.tags))
        filters = '<button data-reset>全部想法</button><h2>年份</h2>'
        filters += ''.join(f'<button data-year="{y}">{y}</button>' for y in years)
        if tags:
            filters += '<h2>标签</h2>' + ''.join(f'<button data-tag="{escape(t)}">#{escape(t)}</button>' for t in tags)
        cards = '\n'.join(p.render() for p in posts)
        common.update(mode='home populated', search=SEARCH, main=f'''
<aside aria-label="筛选想法">{filters}</aside>
<section class="stream">
<div id="query" hidden><svg><use href="#search"/></svg><input type="search" placeholder="搜索正文或标签" aria-label="搜索正文或标签"><button id="close" aria-label="关闭搜索">×</button></div>
<div id="none" hidden>没有匹配的想法。<button data-reset>查看全部</button></div>
{cards}
</section>''')
    (out/'index.html').write_text(LAYOUT.substitute(common), encoding='utf8')
    atom = ['<?xml version="1.0" encoding="utf-8"?>',
            f'<feed xmlns="http://www.w3.org/2005/Atom"><title>李广卫 · liguwe.site</title><id>{ORIGIN}</id>',
            f'<link href="{ORIGIN}"/><link href="{ORIGIN}feed.xml" rel="self"/><author><name>李广卫</name></author>',
            f'<updated>{(posts[0].date if posts else datetime(2026,12,30,10,41,tzinfo=TZ)).isoformat()}</updated>']
    for i, post in enumerate(posts):
        folder = out/'p'/post.slug
        folder.mkdir(parents=True, exist_ok=True)
        links = '<a href="../../index.html#t'+post.slug+'">← 全部想法</a>'
        if i+1 < len(posts):
            links += f'<a href="../{posts[i+1].slug}/">更早一条</a>'
        if i:
            links += f'<a href="../{posts[i-1].slug}/">更新一条</a>'
        main = f'<nav class="jump">{links}</nav>{post.render(True)}'
        title = escape(post.text[:32]) + ' · 李广卫'
        page = LAYOUT.substitute(common | dict(mode='single', base='../../', hero='', search='',
                                  main=main, url=post.url, title=title, description=escape(post.text[:150])))
        (folder/'index.html').write_text(page, encoding='utf8')
        atom.append(f'<entry><title>{escape(post.text[:48])}</title><id>{post.url}</id><link href="{post.url}"/>'
                    f'<updated>{post.date.isoformat()}</updated><content type="html" xml:base="{ORIGIN}">{escape(post.html)}</content></entry>')
    (out/'feed.xml').write_text('\n'.join(atom+['</feed>\n']), encoding='utf8')
    slugs = {p.slug for p in posts}
    for page in out.glob('p/*/index.html'):
        if page.parent.name not in slugs and re.fullmatch(r'\d{8}-\d{6}(-[a-z0-9-]+)?', page.parent.name):
            page.unlink()
    print(f'已生成 {len(posts)} 条想法', flush=True)


def publish(draft):
    """只允许从干净、与远端同步的 main 发布一篇，其他草稿不进入构建。"""
    def git(*args):
        return subprocess.check_output(['git', *args], text=True).strip()

    if draft.is_symlink() or draft.resolve().parent != ROOT/'drafts' or draft.suffix != '.html':
        raise SystemExit('请指定 drafts/ 下的一个 HTML 草稿。')
    post = Thought(draft)
    target = Path('thoughts')/draft.name
    if target.exists() or git('status', '--porcelain', '--untracked-files=all'):
        raise SystemExit('文件已存在或工作区有其他变更，请先单独处理。')
    remote = git('remote', 'get-url', '--push', '--all', 'origin')
    if remote not in ('git@github.com:liguwe/liguwe.github.io.git', 'https://github.com/liguwe/liguwe.github.io.git'):
        raise SystemExit('发布仓库与预期不符。')
    if git('branch', '--show-current') != 'main' or git('rev-parse', 'HEAD') != git('ls-remote', 'origin', 'refs/heads/main').split()[0]:
        raise SystemExit('本地 main 与远端未同步，请先核对。')
    content = draft.read_text(encoding='utf8')
    print(remote, 'main', git('var', 'GIT_AUTHOR_IDENT'), sep='\n')
    print(post.url, content, sep='\n')
    if input('以上内容会公开。输入 publish 确认发布，直接回车取消：') != 'publish':
        return
    target.parent.mkdir(exist_ok=True)
    with target.open('x', encoding='utf8') as f:
        f.write(content)
    build(Path('docs'))
    files = [str(target), 'docs/index.html', 'docs/feed.xml', f'docs/p/{post.slug}/index.html']
    files += git('diff', '--name-only', '--', 'docs/p').splitlines()
    git('add', '--', *files)
    git('diff', '--cached', '--check')
    print(git('diff', '--cached', '--stat'))
    print(git('commit', '--only', '-m', f'feat(随想): 发布 {post.date:%Y 年 %m 月 %d 日 %H 时 %M 分}的记录', '--', *files))
    git('push', 'origin', 'main')
    print('已推送，等待 GitHub Pages 部署。', post.url)


def main():
    os.chdir(ROOT)
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command', required=True)
    sub.add_parser('new')
    sub.add_parser('build')
    sub.add_parser('publish').add_argument('draft', type=Path)
    preview = sub.add_parser('preview')
    preview.add_argument('draft', nargs='?', type=Path)
    preview.add_argument('--port', type=int, default=7001)
    args = cli.parse_args()
    if args.command == 'new':
        path = Path(datetime.now(TZ).strftime('drafts/%Y%m%d-%H%M%S.html'))
        path.parent.mkdir(exist_ok=True)
        with path.open('x', encoding='utf8') as f:
            f.write('<!-- tags: -->\n<p></p>\n')
        print(path)
    elif args.command == 'publish':
        publish(args.draft)
    elif args.command == 'build':
        build(Path('docs'))
    else:
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name in ('assets','media'):
                if (Path('docs')/name).exists():
                    shutil.copytree(Path('docs')/name, out/name)
            build(out, args.draft)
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
