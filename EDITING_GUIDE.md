# 内容编辑指南

仓库：[ZiqianLiao/ZiqianLiao.github.io](https://github.com/ZiqianLiao/ZiqianLiao.github.io)。日常编辑请选择 `main` 分支；如果想先试稿，可以新建分支，确认后再合并。不要把文章放进仓库根目录，也不用手动上传 `dist/`。

## 新增文章／学习笔记

1. 在仓库的 `site/notes/` 打开 **Add file → Create new file**，文件名用小写英文和连字符，例如 `why-i-like-small-tools.md`。也可以在 **Add file → Upload files** 上传已写好的 `.md` 文件。
2. 复制 `templates/note.md` 的格式，填好 `title`、`date`（`YYYY-MM-DD`）、`topic`、`summary`、`status`，然后在第二条 `---` 下写正文。
3. 点击 **Commit changes**。站点构建时会自动生成 `/notes/why-i-like-small-tools/`，笔记列表和首页的 Notes 区块（最新 5 篇）也会更新。

支持段落、`##`／`###` 标题、列表、**粗体**、行内代码、代码块、链接和图片。图片先上传到 `site/assets/`，正文用 `![图片说明](/assets/filename.jpg)` 引用。正文不会自动保存草稿：提交到发布分支的 `.md` 文件会公开显示。

## 新增 experiment

1. 在 `site/experiments/` 新建或上传一个 `.md` 文件，例如 `my-small-tool.md`，参照 `templates/experiment.md` 填写 `title`、`date`、`category`、`summary`、`status` 和正文。
2. 如果已有可访问的演示，填写 `demo_url: https://...`；已有公开代码仓库，填写 `repo_url: https://...`。没有就把字段留空。
3. 如果是纯静态的小网页，可以把 `index.html` 和它用到的文件放在 `site/demos/my-small-tool/`，然后写 `demo_url: /demos/my-small-tool/`。这个目录会原样复制到站点；需要后端或密钥的应用应单独部署，再填它的公开演示链接。

提交后 experiment 会出现在作品页，最新 3 项也会显示在首页，日期较新者排在前面。还没有任何 experiment 时，导航里不显示 Experiments 入口；加入第一项后会自动出现。文章或实验暂时不想公开时，先保存在本地或草稿分支，等准备好再合并。

## 修改主页文字

打开 `site/home.json`，点击铅笔图标编辑这两项：

| 字段 | 页面位置 |
| --- | --- |
| `headline` | 首页大标题 |
| `intro` | 标题下方的介绍 |

只改双引号中的文字，保留字段名、逗号和 JSON 结构。保存并提交后重新构建即可看到效果。首页的笔记和作品区块会根据内容自动出现；空的时候不显示。

About 页的文字在 `build.py` 里，搜索 `page_head("About")` 即可找到。

## 修改配色和小猫

颜色都在 `site/assets/site.css` 开头的 `:root` 里：墨绿 `--green` 只用于小猫和链接、导航的下划线，朱红 `--red` 只用于 logo 的句点和链接悬停时的下划线。小猫由 `build.py` 里的 `cat()` 生成，网站图标是 `site/assets/favicon.svg`；改图案时两处都要改。没有内容的页面和 404 页，小猫会半闭着眼。

## 更新何时会上线

`main` 上的提交会触发 `.github/workflows/deploy.yml` 构建并发布 `dist/`。可在仓库的 **Actions** 查看构建结果；完成后到 [ziqianliao.github.io](https://ziqianliao.github.io/) 核对页面。
