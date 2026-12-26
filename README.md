# FoxOn 🦊

**Fox on what matters.** 聚焦你关心的技术。

[MIT + NO CLAUDE · MITNC-1.0](LICENSE) · Python 3.12 · 仅用标准库

FoxOn 是一个本地运行的中文技术日报与 Web 看板。它按时间窗口聚合新闻、GitHub 项目、论文与社区讨论，按兴趣排序、跨日去重，生成 Markdown。AI 摘要和自动运行均为可选项，发布版默认关闭。

## 界面预览

**情报看板** · 浏览当期精选，按分类或来源筛选，按推荐分排序，查看各话题的报道数量。

![FoxOn 情报看板，展示焦点精选、分类列表、焦点话题和情报概览](docs/screenshots/dashboard.png)

<details>
<summary><strong>我的焦点</strong> · 添加关键词，对照不同来源的报道</summary>

![我的焦点页面，展示 Fox on 关键词输入框和跨来源话题](docs/screenshots/focus.png)

</details>

<details>
<summary><strong>情报详情（深色模式）</strong> · 阅读 AI 摘要、收藏条目或跳转到原文</summary>

![深色模式下的技术新闻详情，展示来源、推荐分、AI 摘要和原文入口](docs/screenshots/detail-dark.png)

</details>

## 快速开始

使用 Python 3.12，无需安装第三方依赖。解压后在 FoxOn 目录打开终端。

```sh
python foxon.py show
python foxon.py run --hours 72
python foxon.py web
```

Windows 下可把 `python foxon.py` 换成 `.\foxon.cmd`，也可双击 `run.cmd` 生成日报，双击 `dashboard.cmd` 打开看板。启动器优先使用 FOXON_PYTHON 指定的可执行文件，其次是项目 .venv、本机已有 Codex Python、系统 python。

日报保存在项目上一级的「技术情报日报」目录。同日重跑会另存带时间的版本。看板只监听 [127.0.0.1:8740](http://127.0.0.1:8740/)，刷新页面读取新文件。打开看板不会触发采集或模型调用。手动启动的服务可按 Ctrl+C 停止。

## 命令行设置

`config` 将改动保存到本机 .env，未指定的选项保留原值。`show` 只显示有效配置和是否有密钥，不会输出密钥或查询系统任务。

```sh
python foxon.py config --ai on --url https://api.deepseek.com --model deepseek-flash --key
python foxon.py config --ai off
python foxon.py config --clear-key
python foxon.py show
```

- `--key` 提示隐藏输入，不要将明文密钥放在命令参数中。自动化可通过 `--key-stdin` 读取标准输入的第一行，或直接使用环境变量。
- 本机 .env 是**明文文件**。只想用系统密钥时省略 `--key`。切换服务时先设置新地址和新密钥，建议在同一条命令完成。改变接口地址将移除旧的本地密钥。`--clear-key` 不会删除系统环境变量。
- 支持兼容 OpenAI Chat Completions 的服务，填写基础地址（含服务要求的 /v1 等路径）或完整 /chat/completions 地址。远程使用 HTTPS，localhost、127.0.0.1 和 [::1] 支持免密 HTTP。请填写服务商实际提供的模型名。其他接口协议需另写适配。
- 启用后，每次有入选条目会向配置的接口发送一次请求，含公开标题与各至多 600 字的摘录，可能产生费用。请求失败、远程无密钥或 AI 关闭时回退原文。

## 每日计划

Windows 使用当前用户的任务计划程序。以下示例依次演示启用、改时间、暂停、恢复，无需全部执行。

```powershell
.\foxon.cmd config --auto on --time 08:00
.\foxon.cmd config --time 09:30
.\foxon.cmd config --auto off
.\foxon.cmd config --auto on
```

时间按本机 24 小时制。单改时间不会开启已停用的任务。暂停后仍可手动生成日报。默认任务名为 FoxOn-Daily，已安装版本可以保留原任务名。任务通过当前 Python 的绝对路径执行 main.py，需登录该用户的 Windows 会话。错过后系统可补跑。换目录或解释器前先停用原任务，确认后在 Windows 任务计划程序中删除旧任务，再在新目录启用。

如果手动修改 .env 或环境变量中的时间和开关，需要执行 `python foxon.py schedule` 同步 Windows 任务。只设置进程临时变量不会让未来的计划任务继承这些变量。其他平台可通过系统 cron 定时运行项目中的 main.py，内置 schedule 仅支持 Windows。

## 环境变量

可复制 .env.example 为 .env，使用 UTF-8 文本，每行一个 KEY=value，不加引号。读取顺序从高到低为进程环境、项目 .env、内置默认值。命令行保存时如果同名环境变量的值不同，会提示先移除冲突。

| 变量 | 发布版默认值 | 用途 |
| --- | --- | --- |
| FOXON_AI_ENABLED | off | 启用或关闭 AI 摘要 |
| FOXON_AI_URL | https://api.deepseek.com | 服务地址 |
| FOXON_AI_MODEL | deepseek-flash | 模型名 |
| FOXON_AI_KEY | 空 | 接口密钥 |
| FOXON_AUTO_RUN | off | Windows 自动任务开关 |
| FOXON_RUN_TIME | 08:00 | 每日运行时间 |
| FOXON_TASK_NAME | FoxOn-Daily | Windows 任务名，多实例时分别设置 |

只有直连 api.deepseek.com 且未设置专用密钥时才读取已有的 DEEPSEEK_API_KEY。用环境变量临时切换到另一个地址时请同时提供对应的 FOXON_AI_KEY。

## 选择内容与使用看板

把 config.example.json 复制为 config.json 后可自定义内容。未复制时直接使用示例配置。hours 支持 24、48、72 小时，limits 指定每栏上限，interests 每组以 1 到 5 的权重开头，exclude 用于屏蔽关键词，feeds 为 RSS / Atom 地址，repos 为 owner/repo。ai.max_output_tokens 只限制输出长度。

- **焦点精选** 展示当期重点条目。点击标题查看详情，Ctrl+K 搜索，右侧书签收藏。点情报概览中的时间范围查看来源状态。
- **我的焦点** 输入关键词，例如 Fox on MCP，或点击话题右侧的加号。ON 表示已聚焦。点击话题按来源对照摘要。自动话题来自标签及跨来源重复的英文词，共同提及不等于独立核实。
- 首页统计当期日报。我的焦点汇总最近 7 个有日报的日期，同日只取最新版，按原文链接去重。焦点、收藏、已读和主题保存在当前浏览器中，清除站点数据会移除这些记录。焦点只筛选已生成的内容，不改变采集规则。
- 历史日报可以切换同日版本。导出下载所选版本完整 Markdown，不受列表筛选影响。

## 测试与发布

```sh
python -m unittest -v
python foxon.py package
```

打包器仅收录 release.py 清单中的源码、测试、界面、许可、说明及示例配置，生成 dist/FoxOn.zip。请勿直接压缩日常运行目录。

history.sqlite3 保存推荐历史，用于过滤前七天重复内容。cache.json 缓存最近 72 小时的来源记录，来源失败时仍按原始时间过滤。外部接口的速率限制和返回条数可能影响覆盖范围，详情见日报末尾的采集记录。


## 许可

FoxOn 采用 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)，标识符为 `LicenseRef-MITNC-1.0`。这是源码可见许可，对 Anthropic 及许可第 2 节所定义的其他主体设有限制。复制或分发时请保留完整许可声明。

[上游归档的 1.0 版文本](https://github.com/the-shop/mitnc/blob/main/versions/MITNC-1.0/LICENSE)
