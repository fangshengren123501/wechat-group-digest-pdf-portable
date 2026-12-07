# 微信群聊精华 PDF

在 Codex 里把群聊整理成一份发给全群看的 PDF。优先收录值得点开的资源、项目 Demo、能照着做的方法和协作机会。可以按天、按周整理，也可以指定日期范围。

## 安装

把下面这句话发给 Codex。

```text
用 $skill-installer 安装 https://github.com/fangshengren123501/wechat-group-digest-pdf-portable/tree/main/skills/wechat-group-digest-pdf
```

安装完开一个新对话。第一次可以用随包的虚构聊天试跑。

```text
用 $wechat-group-digest-pdf 整理随包的虚构群聊样例，生成一份群成员能直接看的 PDF。
```

如果 Codex 没有 `skill-installer`，在仓库点 **Code → Download ZIP**。解压后，把 `skills/wechat-group-digest-pdf` 整个文件夹放进用户目录的 `.agents/skills/`，再开新对话。

## 整理自己的群聊

粘贴群聊文字，或者附上已有的 TXT、Markdown、CSV、JSON 或 JSONL 聊天记录，然后发这句话。

```text
用 $wechat-group-digest-pdf 整理我刚发的群聊记录。保留项目 Demo、资源链接、可复用方法和协作机会。生成 PDF，署名用群内昵称。
```

也可以提供群名和时间范围，请 Codex 从你已登录的微信客户端里查看。这个方式需要当前 Codex 环境能操作微信窗口，以实际可见记录为准。安装后最稳的入口是粘贴文字或提供已经取得的记录。

## 运行环境

- 需要能安装 Skill 的 Codex。AI 总结由运行此 Skill 的 Codex 服务处理。
- PDF 排版脚本随包提供。优先用 Codex 工作区自带的 Python 和 ReportLab 生成 PDF。普通 Python 3.10+ 也能用，脚本会尝试本机的 Edge、Chrome 或 Chromium。中文 PDF 使用系统已有的中文字库。
- 有原生 PDF 工具的 Codex 环境也可以通过自己的工具生成。缺少 PDF 后端时可先得到 HTML，再通过浏览器的「打印」保存为 PDF。
- 提供可以发给全群的记录。摘要只用确认过的群内昵称或匿名，保留经确认可以分享的链接。GitHub 上的内容是 Skill、排版脚本和虚构示例。
