# 2026-11-29 归档与清理验收

基线：`develop` / `aa8d13c4ac5e3aa1f4b9fa29b0401a8de1dd27c6`，开工 Git 状态为空；cwd 与 Git 根目录均为 `/home/agent/shared_workspace/pc/py_upper`。
现有 docs 为大写英文主题 Markdown，另有 benchmarks 子目录；audits 本轮新建。`.gitignore` 第 10/12/13 行分别忽略 .tmp/build/dist。

## 要求检查清单

- [x] 五份报告与四份清单/规则附件逐项记录路径、字节、UTC 修改时间，见 [盘点](INVENTORY.md)。
- [x] 报告全文保持原始字节；每个迁移文件记录 SHA256，见 [清单](manifest.json)。
- [x] JUnit、coverage JSON、startup JSON、环境、命令、脚本、CI HTML/JSON 与 manifest 独立归档。
- [x] 根 README 仅新增 5 行入口，主题索引列出历史对应提交，不将当前未推送提交描述为远端通过。
- [x] 不改业务代码、依赖、CI；不运行全量测试或构建、不使用浏览器、不安装包、不推送、不打标签、不切换分支。

## 删除依据与证据边界

每个原路径的类型、大小、mtime、归档目标或可再生判断见 [逐项删除清单](deletion-inventory.jsonl.gz)（gzip JSONL；使用 Python gzip 或 gzip -dc 读取）。删除前重新核对整个目录条目集合与元数据，逐一核对归档副本 SHA256；新增或变化立即中止。

| 待删目录 | 判断依据 |
|---|---|
| optimization-audit | 三份最终报告已归档；顶层诊断、coverage 三组 JSON/JUnit/命令、成功启动探测均已归档。compat 七版本顶层环境/JUnit/日志及汇总全部归档；venv、pythons、uv-tool、cache、audit-deps 可按版本重建；snapshot 为源码副本；pytest/final/s1/s2/tmp、egg-cache 为测试生成物。coverage 数据库以对应可读 JSON 保存，非另一个独有测量。 |
| ci-audit | round9 报告、四附件、扫描命中、统计、脚本、测试日志/JUnit、head-run 全部非 ZIP 原始证据归档；旧 run 各轮小型日志/JSON/HTML也归档，以便核对失败演进。ZIP 为可再生发行物及已展开的测试 artifact，manifest 与 SHA 复算保留。环境与 actionlint 为可重建工具；其余 pytest/缓存目录为生成物。 |
| cleanup | 历史报告、inventory/state/verification/deletion.log 与脚本全部原样归档。报告中大量旧路径是当时删除/保留清单，不是要求继续存在的证据引用。 |
| builder-rename | 剩余旧 build 归档树为测试/解包/运行库材料；启动所用 libEGL 路径属于可再生运行环境，启动结果、加载命令与产物 SHA 已在 optimization 证据保存。删除不跟随符号链接。 |
| release-lifecycle | system/usr 为用户目录解包工具与系统库，属于可再生环境。 |
| builder-358900、builder-360819、framework-integration | 遗留空目录或空探测目录；没有独有结论数据。 |

11.7 MB 的 all-content-hits.jsonl.gz 是报告明确引用的逐行独有证据，保留完整压缩原件而非抽样；22 MB 路径枚举 filesystem-files.txt 与 symlinks-not-followed.txt 为可再生枚举，保留扫描脚本、汇总、完整内容命中与分类表。未归档全量虚拟环境、wheel 或解包树。

历史 Markdown 绝对链接保持原文，因此迁移后不直接指向旧文件；主题 README 提供可点击相对链接，manifest 提供确定性路径映射。校验脚本同时检查相对链接目标与这些映射，不把历史绝对链接误报为仍在原处。只检查本地文件目标，不联网检查外链或验证历史测试结论。

最新一轮最小证据已永久归档至 compat/evidence；无需在 .tmp 重复保留。`.tmp/build.lock` 和 `.tmp/review` 保持原位，核对 inode、mtime 与锁内容。历史脚本复跑前须重建环境并调整临时路径，归档本身不承诺离线免安装重跑。

实际清理与空间结果见 [清理数据](cleanup-result.json)、[空间数据](space-result.json)；文件与链接检查执行 `python -B docs/audits/check_archive.py`，结果见 [验证输出](validation.json)。

首次链接检查发现两份清单复制的原文有 6 处相对链接失效，已暂停清理并补齐小型相对符号链接（指向仓库内 TEST_LAYOUT、其验证附件及 paths.py），随后复检零错误才执行删除。链接只服务历史清单，不改源文件或报告字节；不创建目录循环链接。使用不支持 Git 符号链接的检出环境时，请从仓库 docs/TEST_LAYOUT.md 与 app/src/utils/paths.py 访问原目标。

## 最终验收数据

- 原有普通文件 76,908 个；本轮第一次空间取样含 1 个临时脚本。
- 原始归档 675 文件（5 报告、4 附件、666 证据），61,709,232 字节，全部 SHA256 一致。
- 删除清单 140,367 个条目（含目录和符号链接），任务自身临时目录也已清理。
- `.tmp`：2,746,318,848 → 24,576 字节；减少 2,746,294,272 字节。
- `docs/audits`：0 → 66,318,336 字节（64M，提交前快照）；扣除归档后净减少约 2.50 GiB，不包含 Git 对象新增空间。
- 链接校验：722 个本地目标，含 12 个历史绝对路径映射；0 错误。
- 提交前 `git status --porcelain` 仅 ` M README.md` 与 `?? docs/audits/`；`git diff --check` 无输出。
- 锁文件及 review 的 inode/mtime 不变，锁文件内容哈希不变。
- 本轮未执行历史测试，历史报告的未验证项仍有效。
