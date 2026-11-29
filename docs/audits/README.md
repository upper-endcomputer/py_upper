# 审计与验证报告

每轮审计/验证报告与关键证据归档到 `docs/audits/<日期>-<主题>/`；日期统一采用归档日期（UTC）。历史正文原样保留，结论只代表报告所列提交与当时环境。

| 主题 | 日期 | 结论一句话 | 对应 commit | 报告 |
|---|---|---|---|---|
| 优化评估与五项整改 | 2026-11-29 | 识别五项改进并完成整改；最终记录 555 passed / 6 skipped，启动来源限制仍保留。 | `50fbd4c` → `aa8d13c` | [评估](2026-11-29-optimization/REPORT.md)、[执行](2026-11-29-optimization/EXECUTION-REPORT.md)、[证据](2026-11-29-optimization/README.md) |
| Python 兼容验证 | 2026-11-29 | 本地 3.8–3.13 通过，当前提交远端全矩阵未验证。 | `aa8d13c` | [报告](2026-11-29-compat/COMPATIBILITY-REPORT.md)、[证据](2026-11-29-compat/README.md) |
| CI round9 | 2026-11-29 | 最终历史运行 21/21 job success，七目标 12,800 条 manifest 复算通过。 | `50fbd4c` | [报告](2026-11-29-ci-round9/REPORT-round9.md)、[证据](2026-11-29-ci-round9/README.md) |
| 历史临时目录清理 | 2026-11-29 | 记录删除 3,702 个路径及其判断、校验，分配空间累计 11.335 GiB。 | 未记录提交；该报告未提交代码 | [报告](2026-11-29-cleanup/REPORT.md)、[证据](2026-11-29-cleanup/README.md) |

## 归档约定

- 根 README 只提供入口，不堆放逐轮正文。
- `.tmp/<任务名>-<唯一编号>/` 只放可丢弃中间物；轮次结束先归档报告、原始日志、JUnit、结果 JSON、环境与复现脚本，再清理旧轮次。
- 归档副本必须与原件逐个 SHA256 一致；不得裁剪报告、修饰失败或把历史成功当作当前提交验证。
- venv、解释器、wheel、下载包、解包树、缓存与测试目录不作为永久证据；保留命令、版本和必要结果以便重建。
- `.tmp/build.lock` 与 `.tmp/review` 原位保留。`clean` 会删除 build，不能将归档移至 build。
- 历史报告中的绝对路径和代码块不改写；各主题 README 与 [迁移清单](manifest.json) 提供旧路径到库内文件的映射。历史绝对链接不保证直接可用，应使用证据导航。
- 本次清理判断及验证见 [归档验收记录](ARCHIVE-VERIFICATION.md)，原件路径/大小/mtime 见 [盘点](INVENTORY.md)。
