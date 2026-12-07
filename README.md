# 微信群聊精华 PDF

在 Codex 里指定微信群名和日期，查询本机记录并生成一份发给全群看的 PDF。优先收录值得点开的资源、项目 Demo、能照着做的方法和协作机会。可以按天、按周整理，也可以指定日期范围。

## 安装

把下面这句话发给 Codex。

```text
用 $skill-installer 安装 https://github.com/fangshengren123501/wechat-group-digest-pdf-portable/tree/main/skills/wechat-group-digest-pdf
```

安装完开一个新对话。第一次可以用随包的虚构聊天试跑。

```text
用 $wechat-group-digest-pdf 整理随包的虚构群聊样例，生成一份群成员能直接看的 PDF。
```

如果 Codex 没有 `skill-installer`，在仓库点 **Code → Download ZIP**。解压后，把 `skills/wechat-group-digest-pdf` 整个文件夹放进用户目录的 `.agents/skills/`，再开新对话。已装旧版的人可以请 Codex 更新原安装目录里的同名 Skill，然后开新对话使用。

## 按群名直接读取

电脑上有已授权、能读取本人记录的 `wechat-cli` 后，直接给 Codex 群名和日期。随包脚本使用 `0.2.4` 的 JSON 接口，并按读取器所在电脑的本地时间查询。

```text
用 $wechat-group-digest-pdf 读取「你的群名」昨天的微信聊天，提取项目 Demo、资源、可复用方法和协作机会，生成 PDF。
```

Skill 通过本机 `wechat-cli` 读取群历史，随后由 Codex 总结并生成 PDF。脚本会检查 `PATH` 与用户目录下的 `wechat-cli-tool/.venv`。读取器在其他目录时，可以在首次使用时把可执行文件的绝对路径告诉 Codex（Windows 指向 `.exe`），或者设置 `WECHAT_DIGEST_READER`。

新电脑要先配好本人授权的读取器。Skill 安装会带上读取调用和 PDF 排版脚本。能读到多新的消息取决于该电脑上读取器的数据覆盖。

已经有聊天记录时，也可以直接提供聊天文字或 TXT、Markdown、CSV、JSON、JSONL 文件。

## 运行环境

- 需要能安装 Skill 的 Codex。AI 总结由运行此 Skill 的 Codex 服务处理。
- PDF 排版脚本随包提供。优先用 Codex 工作区自带的 Python 和 ReportLab 生成 PDF。普通 Python 3.10+ 也能用，脚本会尝试本机的 Edge、Chrome 或 Chromium。中文 PDF 使用系统已有的中文字库。
- 有原生 PDF 工具的 Codex 环境也可以通过自己的工具生成。缺少 PDF 后端时可先得到 HTML，再通过浏览器的「打印」保存为 PDF。
- 摘要只用确认过的群内昵称或匿名，保留经确认可以分享的链接。GitHub 上的内容是 Skill、读取与排版脚本和虚构示例。
