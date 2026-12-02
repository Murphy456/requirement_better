# 制作与阅读检查

在 `12_图文实战指南` 下运行构建与图片导出。HTML 本身不依赖这些制作工具。

```bash
python tools/build.py
python tools/export_images.py --topic G06
python tools/build.py
python tools/verify.py
```

有本机 Playwright Chromium 时，可运行 `python tools/render.py --topic G06`；这条路线会以浏览器截图替换 PNG，并同步更新图片记录。保留独立排版时，不必为完成 HTML 检查而替换图片。

图片导出后再构建一次，用刚生成的 PNG 刷新预览指纹；首建时不要使用包含空图片指纹的早期清单。

受管执行环境中，准备只用于预览的目录：把仓库静态文件复制到 `dist`，排除 Git 元数据和依赖目录；其 `.openai/hosting.json` 写为 `{"static":{"directory":"dist"}}`。运行 `sites-preview start <该目录绝对路径>`，使用它返回的准确 URL，不自行猜端口或启动第二个普通服务器。此操作只启动内部预览，不注册站点、不发布到外网平台。

用云端浏览器打开静态副本中的 `12_图文实战指南/tools/preview.html?topic=G06`。分别选 390、1280，确认内容视口实际宽度；测试目录、自查、图示、表格及工作问题／模块两种入口。截图与真实观察另存。框架视口能检验对应宽度的 CSS 排版，不代表手机硬件、触屏或真实读者效果。

观察文件至少包括专题 ID、两种宽度、实测 `overflow`、`toc`、`answer_toggle`，并保留环境与局限说明。若检查图库，记录按阅读顺序的图片路径、实际加载状态与尺寸。展开检查页的“本次预览的版本指纹”，将其中 article_sha256 与 cards 原样放入观察文件。录入工具只核对这些检查时的指纹，不会替未知版本补盖当前哈希。每种宽度的顶部截图命名为 `G06-390-top.jpg`、`G06-1280-top.jpg`，与观察文件同目录。

```bash
python tools/record_browser.py --topic G06 --observations /绝对路径/G06-observed.json
python tools/verify.py
```

记录工具要求本次观察目录提供截图，并核对观察中的成品指纹与当前文件一致，不会替代浏览器、生成检查结果或判断教学效果。不要把手填的成功值作为实测。内容改动后先重建，再对变动成品重查；旧版本截图不能证明新内容已经检查。
