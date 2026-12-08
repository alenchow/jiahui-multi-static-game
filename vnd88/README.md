# VND88 静态网站

这是一个面向越南语内容的 VND88 静态网站，包含首页与五个内容页面，适配桌面和移动浏览器。共享页头、页脚、移动导航、悬浮 Telegram 联系入口及非首页文章目录由 `assets/site.js` 提供；视觉与响应式规则集中在 `assets/styles.css`。

## 页面

- `index.html`：首页与品牌介绍，不显示面包屑或文章信息条。
- `tai-vnd88.html`：Tải App，部署后通过 `/tai-vnd88` 访问。
- `dang-ky.html`：Đăng Ký。
- `game-bai.html`：Game Bài。
- `no-hu.html`：Nổ Hũ。
- `ban-ca.html`：Bắn Cá。

## 面包屑样式

内容页的面包屑参考 `gamepc 2` 示例：小字号、低对比度文字、金色首页链接和 `/` 分隔符。面包屑位于文章边框内，紧邻 H1，底部间距为 14px。首页不显示面包屑。

当前共享样式：

```css
.breadcrumbs {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 8px;
  color: var(--muted);
  font-size: .8rem;
  margin: 0 0 14px;
  line-height: 1.6;
}
.breadcrumbs a { color: var(--gold); text-decoration: none; }
.breadcrumbs .crumb-separator { color: #777468; }
.breadcrumbs .crumb-current { color: var(--muted); }
```

面包屑与 H1 的距离由面包屑的 `margin-bottom: 14px` 控制；H1 的上边距为 0，因此两者之间不会叠加额外空隙。面包屑锚文本使用 `VND88`。

## 本地预览

请通过本地静态文件服务器预览（不要直接用 `file://` 打开），例如在项目目录运行 `python3 -m http.server 8000` 后访问 `http://localhost:8000/`。页面资源和内链使用站点根路径，共享菜单和文章目录需要启用 JavaScript。

上线前请检查 canonical URL、站点地图、联系信息、下载目标和适用地区的法律及服务信息。

## Analytics

No Google tag or Google Analytics tracking code should be added to current or future pages or articles.

## FAQ 结构化数据

`faq-schema.txt` 作为各页面 FAQ JSON-LD 的维护副本；每个页面只在自己的 `<head>` 内嵌入对应的 `<script type="application/ld+json">`。FAQ 问题和答案必须与该页面可见的 FAQ 一致。更新 FAQ 时，同步更新 `faq-schema.txt` 和对应 HTML 页面；不要把所有页面的 FAQ schema 合并进共享脚本。


## 社交分享与 robots 元标签

HTML 页面保留唯一的 canonical URL，并为搜索结果图片预览设置 `max-image-preview:large`；`index,follow` 是 Google 的默认规则，无需重复声明。每页的 Open Graph 与 X Card 标题、描述、URL 和 WebP 图片应与该页内容对应。不要填写未核实的作者或发布时间。


## Cloudflare Pages URL 规范

内容页的对外地址统一使用无扩展名、无尾斜杠格式，例如 `https://vnd88game.it.com/tai-vnd88`。文章保留在根目录 `.html` 文件中，菜单、正文内链、canonical、Open Graph URL 和 `sitemap.xml` 均使用此格式。根目录 `_redirects` 将旧 `.html` 地址和带尾斜杠地址通过 301 指向规范地址。Cloudflare Pages 部署时请确认 `_redirects` 位于实际发布目录根部，且 Cloudflare Dashboard 中没有与此规则冲突的 Bulk Redirect、Redirect Rule 或 Worker。
