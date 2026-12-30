# 李广卫 · liguwe.site

[打开网站](https://liguwe.site/) · [订阅](https://liguwe.site/feed.xml)

每条想法是一段 HTML，可以只写一句。用 Python 3.9 或更新版本即可。

## 写一条

在工程目录运行 `python3 site.py new`，打开命令输出的草稿路径。文件名决定时间（北京时间）和永久链接。标签可省，多个标签用空格分开。

```html
<!-- tags: 观察 生活 -->
<p>在这里写下想法。</p>
```

## 先在本机看，再决定是否发布

把下方文件名换成刚生成的文件名。预览只读这一条草稿和已公开内容，打开 [本地预览](http://127.0.0.1:7001/)，按 Ctrl+C 退出。修改后重新运行预览。

```sh
python3 site.py preview drafts/20261230-120000.html
python3 site.py publish drafts/20261230-120000.html
```

发布命令会打印原文和目标仓库。输入 `publish` 后，它复制选中的稿件，生成页面，提交并推送到 main。回车取消。原草稿留在本机，`drafts/` 不进 Git。若已提交但推送失败，核对提交后执行 `git push origin main`。

## 维护

- `thoughts/` 中每一份 HTML 都是公开源稿。改稿时保留文件名，运行 `python3 site.py build`，检查差异后逐文件提交并推送。直接改生成页会被覆盖。
- 只使用自己信任的 HTML。公开图片或视频可单独提交至 `docs/media/`，用 `/media/文件名` 引用。请先确认附件和元数据可以公开。整页交互作品可用 iframe 嵌入。
- `layout.html` 是共用模板，样式和浏览器交互在 `docs/assets/`。首页、独立页、Atom 订阅分别在 `docs/index.html`、`docs/p/` 和 `docs/feed.xml`。GitHub Pages 从 main 的 /docs 部署。
