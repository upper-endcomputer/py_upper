# 当前测试布局与迁移结果

起点：develop，`9d3733d02698873bbd7455c794858dee6c1b3ede`，工作树干净。
仓库：`/home/agent/shared_workspace/pc/py_upper`；origin 保持 `git@github.com:upper-endcomputer/py_upper.git`。

本说明取代历史文档中的测试分目录决策。`APP_LAYER_AUDIT.md`、`APP_LAYER_DESIGN.md`、`APP_LAYER_RESULT.md`、`APP_LAYER_VERIFICATION.txt` 保留原文，不能作为当前测试布局说明。

## 验收清单

- [x] 根 tests 全部迁移，无转发、软链接或重复收集。
- [x] 唯一 app/tests/conftest.py，保留假 Qt helper 和固定相邻源码路径。
- [x] 完整旧新映射、路径/导入/数据审计，迁移的 25 个测试模块 AST 与起点一致。
- [x] pytest、CI、编辑器、活跃文档与维护索引同步。
- [x] 全量测试、Qt offscreen、独立 app 实测及原始输出；文档门禁见下方提交记录。
- [x] 第一阶段提交后工作树干净、无 MERGE_HEAD；第二阶段仅记录交付证据，提交后复核结果见 `.tmp/test-consolidation/final-state.txt`。

## 布局与合并方法

所有 32 个测试模块直接位于 `app/tests/`，另有唯一 conftest。24 个构建器模块与 1 个跨层集成模块由根 tests/tools 迁入，原 7 个应用测试模块保留。没有辅助模块或数据文件需要搬迁；根 tests 残留的字节码缓存检查后移除。

从 `tests/tools/*.py` 到 `app/tests/*.py` 均距仓库根两层，所有 `Path(__file__).parents[2]` 保持有效；资源自身的 parents 运算不改。文件名无冲突，已有 `_app` 后缀保留。未发现 `from tests.xxx` 或 scripted_transport；从仓库根实跑验证导入。

根 conftest 只有 sys.path 初始化，没有 fixture。先用 git mv 搬入唯一目标，再合并原应用 conftest：APP 固定为当前文件的 parents[1]，ROOT 为 APP.parent；依次加入 ROOT、ROOT/tools、APP/src，源码优先。不 import appbuild，不读取 APPBUILD_APP_DIR；原 install_fake_binding helper 完整保留，无同名 fixture 冲突。

## 配置与文档

- pytest.ini：testpaths 仅 app/tests。
- validate.yml：兼容性、全量单元、显式 E2E 步骤全部改为 app/tests 下路径，断言和平台矩阵不变。
- .vscode/settings.json：pytestArgs 仅 app/tests；extraPaths 包含应用 src、工具目录、仓库根。
- README：删除两处测试目录隔离描述，明确完整测试重新依赖基座。
- 开发指南：补充当前布局与耦合说明；维护索引更新全部迁移链接。
- .gitignore：现有全局 __pycache__/、.pytest_cache/、.tmp/ 已覆盖新布局，无需修改。无独立 coverage/pyright/mypy 配置需要迁移。
- 迁移 Python 文件保留中文说明与断言，补齐维护规范/索引链接。应用、构建器、launcher、依赖 pin 不改。

## 完整映射

| 旧路径 | 新路径 | 处理 |
|---|---|---|
| `tests/conftest.py` | `app/tests/conftest.py` | 合并原 app conftest，保留工具路径导入 |
| `tests/tools/test_app_contract.py` | `app/tests/test_app_contract.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_audit_regressions.py` | `app/tests/test_audit_regressions.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_build_tool_compat.py` | `app/tests/test_build_tool_compat.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_cache_leases.py` | `app/tests/test_cache_leases.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_cli_lock_help.py` | `app/tests/test_cli_lock_help.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_config.py` | `app/tests/test_config.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_cython_dependencies.py` | `app/tests/test_cython_dependencies.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_doctor.py` | `app/tests/test_doctor.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_e2e_local.py` | `app/tests/test_e2e_local.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_egg.py` | `app/tests/test_egg.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_incremental_build.py` | `app/tests/test_incremental_build.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_launcher_deployment.py` | `app/tests/test_launcher_deployment.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_manifest.py` | `app/tests/test_manifest.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_memimporter_lifetime.py` | `app/tests/test_memimporter_lifetime.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_merged_build.py` | `app/tests/test_merged_build.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_native_deployment.py` | `app/tests/test_native_deployment.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_optimization_fixes.py` | `app/tests/test_optimization_fixes.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_package.py` | `app/tests/test_package.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_pbs.py` | `app/tests/test_pbs.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_qt_prune.py` | `app/tests/test_qt_prune.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_release.py` | `app/tests/test_release.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_startup_bytecode.py` | `app/tests/test_startup_bytecode.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_trim.py` | `app/tests/test_trim.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_verify.py` | `app/tests/test_verify.py` | git mv；目录深度不变，测试 AST 不变 |
| `tests/tools/test_wheels.py` | `app/tests/test_wheels.py` | git mv；目录深度不变，测试 AST 不变 |
| `app/tests/conftest.py` | `app/tests/conftest.py` | 原应用职责并入唯一 conftest |

## 耦合影响（设计判断，实测另列）

完整 app/tests 重新依赖 tools/appbuild；构建器与 launcher 回归还需要仓库配置、工具、原生源码和 CI 文件。跨层 test_app_contract 同时依赖应用命名与构建配置。原应用测试的源码定位仍不受 APPBUILD_APP_DIR 影响，应用本体无需导入 appbuild。

上游更新可能冲突于 app/tests/conftest.py、迁回的构建器测试、pytest.ini、validate.yml、编辑器配置、README 与维护索引。整包复制 app 也会带走基座回归，替换 app 时必须保留这批测试；本次按用户决定接受该耦合，不添加兼容转发或通过 skip 隐藏。

## 验证

验证原始输出将保存在 `TEST_LAYOUT_VERIFICATION.txt`；失败尝试与最终结果均保留。

### 实测结果

- 起点 clone：512 passed / 4 skipped / 0 failed，16.14s；迁移后：512 passed / 4 skipped / 0 failed，16.32s。根目录执行无导入错误、无重复收集。
- 相对任务给定 511/4 多出的唯一用例：起点提交 9d3733d 已加入 `test_existing_origin_dependency_is_normalized_without_copying`。本次没有增删用例；4 个 skip 均为原有 Windows 特性 2 项、显式启用的真实 E2E 2 项。
- 初次环境尝试 510 passed / 5 skipped / 1 failed：相对 PYTHONPATH 导致换 cwd 的子进程找不到 cython，PATH 缺少现有 patchelf 导致额外跳过。改成同一依赖位置的绝对路径并加入已有 bin 后，起点和迁移后全部通过；未安装依赖或改变 skip。
- 仓库 Qt：GUI OK offscreen，退出 0。conftest 外部 APPBUILD_APP_DIR 探针：始终导入本仓库相邻 src，sys.modules 无 appbuild，退出 0。
- `.tmp/test-consolidation/app-only` clone 只复制 app：全量 app/tests 收集失败，16 errors，退出 2；错误为缺少 appbuild。应用本体仍 GUI OK offscreen，退出 0。该结果证实完整 app 测试重新依赖 tools/appbuild；不能把应用可启动解释为完整测试可独立运行。

### 阶段提交

第一阶段：测试迁移、配置和活跃文档；全量、边界与门禁验证后本地提交。
第二阶段：补齐提交编号与最终核验记录。均不 push、不打 tag、不改 remote。

文档门禁：`python tools/check_comments.py` 输出 `检查 142 个跟踪文件，发现 0 个问题`，退出 0。原始日志在 `.tmp/test-consolidation/`；入 Git 的汇总仅去除行尾空白以满足 diff --check，内容与退出码保留。

第一阶段本地提交：`e338772` — `refactor: consolidate all regression tests under app/tests`。第二阶段为本说明的提交记录与证据收尾，最终 SHA 由 `git log -2 --oneline` 给出，避免自引用提交哈希。
