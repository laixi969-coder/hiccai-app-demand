# 商店采集与评论计数

脚本使用 Python 3.9 及以上的标准库，可从任意工作目录运行。把下面示例中的 `<技能目录>` 替换为当前 Skill 的实际目录。数据写到本次调研的工作目录。文件名可自行指定，分地区和批次留存即可。

## 公开帖子与跨区商店采样

1. 选几个目标人群常用的 Reddit 社区，也可从 r/SomebodyMakeThis 找线索。可在公开网页搜索中试 `site:reddit.com/r/社区名 "how do you" 任务词`、`"I have to manually"` 或产品名加具体抱怨。逐篇阅读公开原文和对话，区分楼主、使用者、开发者自荐及反例。从回复的分享菜单或日期链接取得固定链接；搜索摘要仅用于定位。遇到无法查看的讨论，改找可打开的原帖，记录该来源缺失。
2. 下例用同一款产品分别读取美国、英国和日本商店，地区可换成对应的两字母代码（英国为 `gb`）。已知产品可直接用 ID；未知产品先在相应市场用 `search` 查任务词。在各地区分别存文件、分别计数，保留实际可得条数和查询时间。

~~~sh
for region in us gb jp; do
  python3 '<技能目录>/scripts/app_store.py' reviews --country "$region" --app-id 1303222868 --limit 50 --out "work/paprika-$region.json"
done
~~~

3. 在苹果样本中查找相关措辞，随后读整条评价、好评和不同意见，核对与 Reddit 用户描述的关系。引用苹果返回的具体评论页及评价 ID、日期和版本。近期 RSS 会翻页，原条目可用标题、ID 和采集日期辨认；提供可核验的单条链接时优先用它。报告用简短原句或转述，公开分享时无须附上整批评论或用户档案。
4. 此方式的「零费用」指额外数据接口费。公开网页阅读与接入 Reddit 官方 Data API 是两种访问方式。持续用 API 获取数据时，按用途另查审批、OAuth 和收费条件；默认流程使用公开可见的资料。[Reddit 开发者访问说明](https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data)

## 采集中文搜索联想

~~~sh
python3 '<技能目录>/scripts/suggestions.py' --term '课程表' --out work/bilibili-suggestions.json
~~~

保存 B 站公开搜索框建议的原始顺序、查询 URL 和采集时间。可以多次传入 `--term`。运行后打开相关帖子、视频评论或产品社区中的原始用户反馈，核实用户想完成什么任务。平台建议中的内容词和工具需求可能混杂，例如“课程表绘画”和“课程表导入”意图不同。用户指定其他平台时，以目标平台的公开页面或已提供的材料为准。

## 查商店前排

~~~sh
python3 '<技能目录>/scripts/app_store.py' search --country cn --term '课程表' --term '无广告课程表' --limit 10 --out work/cn-search.json
~~~

每个词保留查询 URL 和接口原始顺序，包括 App ID、名称、商店链接、评分人数、平均分、最近更新时间、开发者、下载价及币种。可重复传入 `--term`。搜索条数取 1 至 200。看是否有持续更新时，最好再查商店版本历史，单个日期只告诉你最近更新的时间。比较价格要展开商店详情页里的内购，下载价为零的 App 也可以收费。[苹果搜索接口参数](https://performance-partners.apple.com/search-api)

记录主词与具体场景词各自的来源、前排有哪些直接竞品、打算用哪个词继续试、理由是什么。若相关产品普遍只有少量评分，该词提供的规模证据较弱。若评分人数多、均分高且近期仍有更新，通常说明已有成熟选择。若多人评分但均分低，或热门产品已很久未更新，去评论中核实具体缺口。商店返回均分为空、或同时显示零评分人数和零均分时，记为“暂无评分”。搜索量、下载量和预期收入需要各自的证据。

## 取近期评论

从刚得到的结果选出直接竞品，使用该地区的 App ID。下面两个 ID 仅用于课程表示例。

~~~sh
python3 '<技能目录>/scripts/app_store.py' reviews --country cn --app-id 1553402284 --app-id 573868981 --limit 500 --out work/cn-reviews.json
~~~

此命令读取苹果公开的近期评论 RSS，每款最多尝试 10 页，以实际可取条数为准。文件按 App 保留 ID、星级、日期、版本、标题、正文、页码和每页来源 URL。页内与跨页都按 App 内的评论 ID 去重。每款附请求数、实得数、停止原因和失败页。搜索和评论采集均保留 UTC 开始与结束时间。

退出码 0 表示请求已正常结束，空结果和可用评论较少也可能正常。退出码 1 表示部分或全部请求失败，已有结果仍保存在输出文件。查看每项的 `status` 和评论的 `stop_reason`。如果明确限流，保留本轮采样情况，稍后只补缺失来源，或使用商店公开页面、用户导出材料。公开 RSS 是可用性可能变化的渠道。App Store Connect 的评论 API 供管理自己拥有相应权限的 App。[苹果评论管理说明](https://developer.apple.com/documentation/appstoreconnectapi/customer-reviews)

对 Android 记录具体应用市场、国家或地区、查询词、设备或网页入口。可访问公开页面时使用实际可见的字段，出现缺项可原样注明。Google Play 开发者评论 API 需要对相应应用有权限。可将用户授权的导出整理成下面的 CSV，沿用同一套计数方法。[Google Play 评论 API](https://developers.google.com/android-publisher/reply-to-reviews)

## 评论计数

先对所取样本计算星级分布。

~~~sh
python3 '<技能目录>/scripts/review_counts.py' --reviews work/cn-reviews.json --out work/stars.json
~~~

Android 或用户自带的数据可用 UTF-8 CSV，至少保留 `app_id,review_id,rating` 三列。正文、标题、日期和链接另列保存以供阅读。无平台 ID 的导出可用稳定的“文件名加原始行号”，重叠导出先去重。匿名化访谈采用单独记录，无需赋星。未知星级留空，计数器将其列为缺失。

先逐条阅读要分析的样本，再生成 `app_id,review_id,labels` 三列的 CSV，其中一行代表一条已审阅评论，多主题用 `|` 分隔。已经读过但没有对应主题时保留空标签，这行仍计入已读分母。未读的不写入标签表。不要用关键词直接代替人工或模型的语义标注，例如“已经去广告，很好用”与“误触广告导致跳转”表达了不同的体验。

~~~sh
python3 '<技能目录>/scripts/review_counts.py' --reviews work/cn-reviews.json --labels work/labels.csv --out work/themes.json
~~~

输出包含总体和分 App 两种口径。星级占比用实际有星级的去重评论数作分母。主题在所有已标注评论中的占比用 `in_coded / coded_reviews`，在已标注一二星评论中的占比用 `in_coded_one_two_star / coded_one_two_star`。分母为零时写“无可计样本”。同一条可有多个主题，所以多个主题的占比可能合计超过 100%。抽样标注时报告选取规则和范围，将全量星级统计与抽样主题统计分别说明。

引用某条苹果评论时，附该 App、评论日期和 ID，并链接到其记录的具体 RSS 页或商店评论页。近期书面评论的星级分布和商店页面上所有历史评分的均分，分别对应不同人群与时间窗口。
