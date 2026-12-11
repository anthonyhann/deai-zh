# 规则库的出处

> 规则文件 `source` 一栏里的编号对应下表。出处为「用户提供」的条目来自提出这个 skill 的需求；「维护者补充」的条目是整理规则时凭经验加入的，还没有找到公开出处，状态记为待确认。
>
> 调研的完整过程见 `docs/research.md`。

## 叙事类

| 编号 | 来源 | 网址 |
|---|---|---|
| N1 | 钛媒体《AI写小说的套路被扒光了》，转述论文 StoryScope（arXiv 2604.03136） | https://www.tmtpost.com/8008644.html |
| N2 | 澎湃新闻《网文编辑拒绝AI投稿，为什么AI写小说有股伪人感？》 | https://www.thepaper.cn/newsDetail_forward_30189980 |
| N3 | 微信公众号「字符宇宙创意写作」《连大神作者的手写书名，都被当成了 AI！？》 | 公众号文章，没有固定链接 |
| N4 | B 站专栏《哪款 AI 写作软件能做到「设定不忘」与「去AI味」》 | https://www.bilibili.com/opus/1178351666701795349 |
| N5 | 人人都是产品经理《去「AI味儿」大作战》 | https://www.woshipm.com/share/6053243.html |
| N10 | 百度贴吧 deepseek 吧里关于角色扮演对话的讨论 | https://tieba.baidu.com/hottopic/browse/hottopic?topic_id=28368229 |
| 用户 | 需求里列出的 13 条口癖 | 无 |
| 维护者补充 | 整理规则时凭经验加入 | 待补 |

## 说明类

| 编号 | 来源 | 网址 |
|---|---|---|
| E1 | 人人都是产品经理《3招秒去AI味》 | https://www.woshipm.com/ai/6244919.html |
| E2 | 企服科学《DeepSeek式的AI味，越来越让人受不了了》 | https://qifukexue.com/?p=16332 |
| E3 | 宝玉博客《别再用提示词去 AI 味了》 | https://baoyu.ai/blog/2026-02-14/remove-ai-writing-flavor |
| E4 | GitHub `gdnaiteab/my-claude-scholar` 的 `ai-flavor-words.md` | https://github.com/gdnaiteab/my-claude-scholar/blob/39fc9cd569b267b6eadf638a63afc88a922719d4/team/language-editor/knowledge/ai-flavor-words.md |
| E5 | GitHub `xushuodasd/feelfish-pro-ai-writing-kit-` 的 `Anti_AI_Knowledge.md` | https://github.com/xushuodasd/feelfish-pro-ai-writing-kit-/blob/76dde16db0b0b8f323ae73bac685572022f3d239/rules/Anti_AI_Knowledge.md |
| E6 | 掘金《stop-slop：教AI消除写作口癖》 | https://juejin.cn/post/7644783891102973994 |
| E7 | 掘金《用 no-ai-slop 去掉你文章里的 AI 味》 | https://juejin.cn/post/7665417513740779572 |
| E8 | 量子位《ChatGPT爱用破折号是病》 | https://www.qbitai.com/2025/11/353144.html |
| E10 | GitHub `hongcha1101/de-aigc-ch`，词句清单和检测脚本 | https://github.com/hongcha1101/de-aigc-ch |
| E11 | 同上仓库的学术依据说明 `references/academic.md` | 同上 |
| 内部复盘 | 一个内部需求文档 skill 的写作复盘和它的模糊词表（未公开） | 无 |

## 用词差错

| 编号 | 来源 | 网址 |
|---|---|---|
| YJ | 《咬文嚼字》历年「十大语文差错」汇编 | https://baike.baidu.com/item/%E5%8D%81%E5%A4%A7%E8%AF%AD%E6%96%87%E5%B7%AE%E9%94%99/5886044 |
| GW | 中国新闻出版广电报《咬文嚼字》编辑部发布「2024年十大语文差错」 | http://epaper.chinaxwcb.com/app_epaper/2025-01/08/content_99853204.html |
| BJ | 重庆理工大学学术期刊编辑部《常见的15种编辑校对错误》 | http://bjb.bctb.edu.cn/2021/0520/c835a11878/page.htm |
| ZM | 百家号「啄木鸟」栏目，语病辨析（发布机构未核实） | https://baijiahao.baidu.com/s?id=1883777401242114575 |
| ZK | 郑州教育信息网，中考语文病句类型 | https://ztc.zzedu.net.cn/bkzn/05/22296866.shtml |

## 参考过但没有复制内容的仓库

`MrGeDiao/shuorenhua`、`tentenco/shuorenhua-zh-tw`（都是 MIT 许可）和 `1-SKILL/shuorenhua`（没有许可证）。本 skill 借鉴了它们先划定可改范围、改完逐条列出改动的做法，没有复制它们的规则原文。

## 统计特征的参考值是怎么定的

统计特征的参考值起初沿用 `hongcha1101/de-aigc-ch` 的数值。实现时用 7 份人写或人改过的文档和 4 份模型生成的文档试了一遍，做了三处调整：

| 调整 | 原因 |
|---|---|
| 「句子长短过于均匀」从「连续 5 句两两相差不超过 8 个字」改为「全文字数的离散程度不超过 0.5」 | 按原来的算法，人写的文档也几乎全部超标，没有区分度。改用离散程度后，样例里人写或人改过的文档在 0.6 以上，模型生成的文档在 0.51 到 0.68 之间 |
| 冒号密度从每百字 1.5 次放宽到 2 次 | 表格多的文档冒号天然偏多，一份人工填写的模板在 1.5 这个数值上刚好超标 |
| 段落长短的离散程度定为 0.3 | 样例里人写和模型生成的文档都在 0.7 以上，这个数值只会标出极端情况 |

这五项统计特征的状态都是待确认：样例数量少，参考值只能标出比较明显的情况。积累更多样例后再调整。

## 还没有确认的内容

- 需求里的 13 条口癖有 5 条没有找到公开出处，出处记为「用户提供」。
- 「登录 / 登陆」「的 / 地 / 得」两组常见差错没有找到权威出处，没有收进规则库；后者只放在需要读上下文判断的清单里。
- 标为「维护者补充」的规则共 41 条，状态是待确认。需要逐条补充出处；确认适用的，把状态改为启用。
