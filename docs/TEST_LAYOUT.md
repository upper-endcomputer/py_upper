第9轮更新：目录白名单已解除。根 conftest.py 按Git项目文件归属全仓发现测试（包含未跟踪新增文件）；pytest.ini不再设置testpaths。完整pytest收集结果仍须与磁盘模块集合严格相等且无重复。下面的数字及迁移过程为历史证据，不作为当前覆盖上限。

当前审计补充（2026-11-29）：README/egg 路径校验修复后全量 520 passed / 4 skipped，应用 62 passed，工具 458 passed / 4 skipped；新增 4 个密钥/Windows 归档路径参数化场景，34 个测试模块不变。下面的 516/4 等数字是 a9b7164 及之前测试布局迁移的历史基线。

当前命名更新：基座包为 tools/builder，启动器测试子目录为 tests/tools/builder；本轮移除旧表拒绝测试，517/4 回到 516/4，34 模块；其他断言不变。以下覆盖表保留上轮验证边界；本轮命令原文见 TEST_LAYOUT_VERIFICATION.txt。

# 根 tests 分类布局与 launcher 验证

本说明取代此前“所有测试并入 app/tests、app/pytest.ini 为权威”的决定。
迁移起点为 develop 的 `fa7d059`；历史过程仍可从该提交读取。本轮不 push。
应用功能、launcher 实现、打包行为、依赖 pin 和 remote 均未改动。
完整命令、stdout、退出码见 [验证原文](TEST_LAYOUT_VERIFICATION.txt)；本机完整日志在 `.tmp/test-layout/`。

## 验收清单

- [x] 32 个原测试模块全部迁移，7 个应用模块与 25 个基座模块归属明确，既有断言保留。
- [x] 根 pytest.ini 是唯一权威；移除 app/tests、app/pytest.ini 和全部 require_base 收集期跳过。
- [x] 新增布局契约和 launcher 无编译器契约，补真实退出码/NO_DIALOG 与缓存回退探针。
- [x] 全量、应用、基座、独立应用副本与显式 E2E 全绿；不存在新增 skip。
- [x] 旧提交结构负例、隐藏基座 import 负例、launcher 源码读取负例均以退出码 1 被门禁拒绝。
- [x] 本机 Linux 编译探针、真实构建 --run、--verify、最终 dist 二进制 GUI/import smoke 均通过。
- [x] CI、编辑器、README、架构/开发文档及维护索引同步；中文维护门禁为 0 问题。

## 目录、配置与防遗漏契约

```text
pytest.ini / conftest.py     全仓项目测试收集；唯一配置
app/                         应用源码、资源与应用配置；不再携带测试
tests/conftest.py            ROOT、ROOT/tools、ROOT/app/src；不 import builder
tests/app/conftest.py        固定 ROOT/app/src，保留 install_fake_binding
tests/app/test_*.py          7 个应用模块
tests/tools/test_*.py        22 个模块：原 21 个 + 布局契约
tests/tools/builder/        5 个模块：原 4 个 + launcher 契约
```

`python -m pytest` 全量；`python -m pytest tests/app` 仅应用；`python -m pytest tests/tools` 仅基座（包含 launcher）。
CI 的兼容性测试、全量单测和 E2E 路径已同步；独立应用门禁仍执行 `python tools/check_app_tests.py`。
没有软链接、转发模块或双重 testpaths。fake Qt helper 仍归应用 conftest，基座测试不依赖它。

`tests/tools/test_test_layout.py` 从 Git 未忽略的工作树文件中发现全部 test_*.py，包含新增未跟踪文件，
不再限定目录，任意Git项目路径中的测试都必须被真实收集。
它另起 pytest --collect-only -q 进程，用实际 node id 推导模块集合，要求与磁盘集合相等且 node id 不重复。
因此空测试模块、误放模块、被收集配置漏掉的模块都会失败；没有人工模块清单。
范围排除 Git 忽略的 `.tmp`、runtime、构建产物及第三方测试缓存，这些不是仓库维护测试。
本机另行实测 app/tools 的收集集合交集为 0、合集等于全量。

`tools/check_app_tests.py` 先拒绝旧目录/旧配置，再检查 tests/app（含 conftest/helper）的 import 和源码路径：
builder 直接导入、tools.builder 导入、显式动态导入及 launcher 源码路径均失败。
随后只复制 app、tests/app、tests/conftest 与最小 pytest.ini 到仓库 `.tmp` 下，实际跑 pytest，
要求 exit=0、至少一个 passed、errors=failures=0，禁止缺基座类 skip。副本没有 tools/launcher。
这既防止测试依靠外层目录偷偷运行，也防止 importorskip/require_base 把耦合掩盖为成功。
本机副本实测为 62 passed、0 skipped。

原 25 个 require_base 调用全部删除。tests/tools 缺基座会正常 import/文件读取报错；不再转换为 skip。
独立副本只复制应用测试，所以它从旧模式的“62 passed + 25 个缺基座模块跳过”变为“62 passed + 0 skipped”。
完整仓库原本有基座，require_base 从未造成基线中的 4 个 skip，所以删除它不改变全量通过/跳过数。

## 数量与跳过核账

| 范围 | 起点 fa7d059 | 本轮 |
| --- | --- | --- |
| 模块 | 32：应用 7 + 基座 25 | 34：应用 7 + 基座 27（其中 builder 子目录 5） |
| 全量 | 512 passed / 4 skipped | 516 passed / 4 skipped |
| 应用 | 62 个用例，模块迁移不增减 | 62 passed / 0 skipped |
| 基座 | 450 passed / 4 skipped（全量扣除应用） | 454 passed / 4 skipped |
| 显式 E2E | 3 个用例，不增减 | 3 passed / 0 skipped |
| launcher 专属 | 原 13 个用例 | 16 passed / 0 skipped |

新增恰好 4 个用例：布局收集契约 1、launcher CMake/生成契约 1、退出码/NO_DIALOG 原生探针 1、
不可用缓存覆盖路径的原生回退探针 1。后两者扩展原 launcher_deployment 模块；没有删除或放宽旧断言。
原 32 模块逐一 AST assert 核账见 `.tmp/test-layout/assertion-audit.txt`，每个模块的既有断言数未减少。

默认全量的 4 个 skip（与迁移前原因一致）：

| 模块 / 用例 | 原始原因 |
| --- | --- |
| tests/tools/test_build_tool_compat.py / Windows pyconfig pragma | the auto-link pragma belongs to the Windows pyconfig.h |
| tests/tools/test_build_tool_compat.py / Windows GUI child handles | handle inheritance for GUI-subsystem children belongs to Windows |
| tests/tools/test_e2e_local.py / third_party_dependency | set BUILDER_E2E=1 to run the full local build E2E |
| tests/tools/test_e2e_local.py / application_owned_native_libraries | set BUILDER_E2E=1 to run the full local build E2E |

本机是 Linux ARM64，前两项不适用；后两项通过显式 E2E 命令已实际运行成功。
其他操作系统可能存在平台专属 skip，不能将本机 4 个 skip 数机械套用到所有 CI runner。

## launcher 覆盖核账

| 层次 / 覆盖 | 位置及方式 | 本机实际证据 | CI 覆盖边界 |
| --- | --- | --- | --- |
| CMake 与生成契约 | builder/test_launcher_contract.py；解析真实 CMake、package.py，并实际生成 embedded C++ | 无编译器也可运行；无 skip；覆盖 Win32 GUI、静态 CRT、HAVE_SNPRINTF、console 开关、三个编译定义、entry/smoke 内容 | 本轮新增，已接入 Unit tests；尚未推送，因此未在 CI 运行 |
| 路径定位、argv0、PATH/symlink、Unicode、缓存 | builder/test_launcher_deployment.py；include 真实 PyUpper.cpp 并编译 | Linux c++ 实跑；不可用缓存路径以普通文件阻断后真实回退；原只读检查断言保留 | 历史 Unit tests 步骤成功；POSIX symlink 用例在 Windows skip，编译器不可用也有原有 skip，API 步骤结论不足以证明每例无 skip |
| 错误框及退出码 | 同模块；真实 report_fatal，拦截 system；真实 main.cpp 链接返回 37 的 PyUpper::run stub | NO_DIALOG=1 无 DIALOG_CALLED；对照组有；main 子进程 exit=37 | 本轮新增 Linux 断言；Windows/macOS 弹框 API 尚未拦截验证，非 Linux 不执行这部分 |
| embedded/crash/sidecar 三模式 | 从 PyUpper.cpp 提取嵌入 Python bootstrap 并用隔离解释器执行 | 三种模式实际运行，异常原文/报告与 sidecar 输出均有断言 | 历史 Unit tests 成功；这是 bootstrap 测试，不是完整原生 launcher 的三模式故障注入 |
| startup 字节码 | builder/test_startup_bytecode.py | fixture 使用宿主真实解释器预编译，验证搬迁相对路径、源文件修改使旧字节码失效、跨目标不执行解释器 | 历史 Unit tests 成功，逐例原文不可获取时不推定每例执行状态 |
| 缓存租约及淘汰 | builder/test_cache_leases.py | 真实 C++ CacheLease/prune 探针，编译与运行 exit=0 | 历史 Unit tests 成功，原编译器可用性 skip 条件保留 |
| memimporter 生命周期、导出序号 | builder/test_memimporter_lifetime.py | 编译提取的 C 源码片段，stub Windows/Python API，探针 exit=0 | 历史 Unit tests 成功；这不能替代 Windows 上完整 PE 装载/卸载压力测试 |
| native 部署与迁移 | tests/tools/test_native_deployment.py、test_e2e_local.py | 基座通过；显式 E2E 3 passed，含真实原生依赖、移动安装目录、只读权限位与安装目录不变快照 | 历史 8 个 native job 的 E2E 步骤均 success；本机权限较高，chmod 去写位不能证明内核强制只读挂载行为 |
| verify 与 launcher import smoke | tools/builder/verify.py；build --run 运行 target/launcher smoke | `SMOKE PASS 1 modules (launcher registers merged bundles)`、`SMOKE PASS launcher`；最终 dist 再直接运行 smoke 成功 | 历史 integration 构建步骤 success；不是仅 mock 的 verify 单测 |
| 真实 Qt GUI | tools/build.py --run；最终 dist/Upper/Upper | `GUI OK offscreen`，exit=0 | 历史 --run=true 的 Linux x86_64、Windows x64/ARM64、macOS 两架构及 Python3.8 兼容行有 GUI 就绪断言；Windows x86 run=false |
| TGZ/DEB 解包启动 | tools/ci_release.py；CI linux-arm64 release 步骤 | 本轮未重建发行包；本机已有缺桌面依赖的 DEB 限制仍在，不将它计作本轮本机成功 | 历史 run 46205288425 的 ARM64 release 步骤及两份 release-evidence annotation 证明 TGZ/DEB 解包 `GUI OK offscreen`、exit=0 |

特别澄清：CLI `--verify` 只执行静态检查（本轮 exit=0，`PASS native binaries checked=52`）。
`SMOKE PASS launcher` 来自 --run 流程调用 builder.verify.run_launcher_smoke；最终 dist 二进制也以 BUILDER_SMOKE=1 直接验证。
报告不把 --verify 的静态输出冒充 launcher smoke。

CI 历史证据已在本轮重新通过 GitHub API 读取：run `46205288425`，commit
`9d3733d02698873bbd7455c794858dee6c1b3ede`，conclusion=success，15 success / 0 failure。
URL：https://github.com/upper-endcomputer/py_upper/actions/runs/46205288425 。
原始 run/jobs 在 `.tmp/test-layout/ci-{run,jobs}.json`；解包冒烟 annotation 在 `.tmp/test-layout/ci-annotations.json`。
本轮没有 push，没有本轮 HEAD 的远端运行；历史成功不代表当前新增用例在远端已验证。
Actions API 的步骤 success 不能推出隐藏在 pytest 内的逐用例 skip 清单；完整日志下载 API 本轮返回 HTTP 403：`Must have admin rights to Repository.`；此部分无法自证。

## 逐文件迁移映射

| fa7d059 旧路径 | 本轮路径 |
| --- | --- |
| `app/tests/conftest.py` | `tests/app/conftest.py`（固定路径及 fake Qt）；共享路径拆至 `tests/conftest.py` |
| `tests/tools/test_cython_dependencies.py` | `tests/tools/test_cython_dependencies.py` |
| `tests/tools/test_release.py` | `tests/tools/test_release.py` |
| `tests/tools/test_verify.py` | `tests/tools/test_verify.py` |
| `tests/tools/test_incremental_build.py` | `tests/tools/test_incremental_build.py` |
| `tests/tools/test_trim.py` | `tests/tools/test_trim.py` |
| `tests/app/test_qt_compat.py` | `tests/app/test_qt_compat.py` |
| `tests/tools/test_cli_lock_help.py` | `tests/tools/test_cli_lock_help.py` |
| `tests/tools/test_qt_prune.py` | `tests/tools/test_qt_prune.py` |
| `tests/tools/test_doctor.py` | `tests/tools/test_doctor.py` |
| `tests/tools/builder/test_memimporter_lifetime.py` | `tests/tools/builder/test_memimporter_lifetime.py` |
| `tests/app/test_audit_regressions_app.py` | `tests/app/test_audit_regressions_app.py` |
| `tests/tools/test_pbs.py` | `tests/tools/test_pbs.py` |
| `tests/tools/test_optimization_fixes.py` | `tests/tools/test_optimization_fixes.py` |
| `tests/app/test_async_lifecycle.py` | `tests/app/test_async_lifecycle.py` |
| `tests/tools/test_manifest.py` | `tests/tools/test_manifest.py` |
| `tests/tools/test_native_deployment.py` | `tests/tools/test_native_deployment.py` |
| `tests/tools/test_egg.py` | `tests/tools/test_egg.py` |
| `tests/tools/builder/test_startup_bytecode.py` | `tests/tools/builder/test_startup_bytecode.py` |
| `tests/tools/test_wheels.py` | `tests/tools/test_wheels.py` |
| `tests/app/test_mvvm.py` | `tests/app/test_mvvm.py` |
| `tests/app/test_mvvm_example.py` | `tests/app/test_mvvm_example.py` |
| `tests/tools/test_app_contract.py` | `tests/tools/test_app_contract.py` |
| `tests/app/test_optimization_fixes_app.py` | `tests/app/test_optimization_fixes_app.py` |
| `tests/tools/test_e2e_local.py` | `tests/tools/test_e2e_local.py` |
| `tests/tools/test_audit_regressions.py` | `tests/tools/test_audit_regressions.py` |
| `tests/app/test_app.py` | `tests/app/test_app.py` |
| `tests/tools/test_package.py` | `tests/tools/test_package.py` |
| `tests/tools/builder/test_cache_leases.py` | `tests/tools/builder/test_cache_leases.py` |
| `tests/tools/builder/test_launcher_deployment.py` | `tests/tools/builder/test_launcher_deployment.py` |
| `tests/tools/test_build_tool_compat.py` | `tests/tools/test_build_tool_compat.py` |
| `tests/tools/test_config.py` | `tests/tools/test_config.py` |
| `tests/tools/test_merged_build.py` | `tests/tools/test_merged_build.py` |

新增 `tests/tools/test_test_layout.py` 与 `tests/tools/builder/test_launcher_contract.py`；删除 `app/pytest.ini`。

## CTest/gtest 决定与用户问题

本轮明确不引入 CTest/gtest。pytest 已负责无编译器静态契约、真实 C++ 小探针及完整产物进程，
增加第二套 runner 不能填补当前主要缺口。PyUpper.cpp 同时耦合 Python C API、动态装载、文件系统和平台 UI；
要建立真正隔离的 C++ 单测目标，需要拆出逻辑或注入这些边界、stub Python 函数表与 OS API，
还要维护跨平台 target、依赖和 CI 矩阵。本轮只有测试布局和覆盖补强，不以大范围生产代码重构换框架。
触发引入的条件是：出现可独立编译的纯 C++ 组件，或需要 ASan/UBSan/线程生命周期的密集故障注入且现有进程探针无法定位。
届时先为该组件建立 CTest target；只有出现大量 fixture/参数化断言需求再引入 gtest，不能让 Python API stub 验证替代真实嵌入运行。

(a) 根 tests 分 app/tools/launcher 本身不能保证不漏测。本轮通过“磁盘发现 == 实际 collect-only 模块集合”、
无重复 node id、禁止源码目录藏测试、app/tools 合集与交集实测，以及独立应用正反门禁，把布局造成的静默漏收集变成失败。
它不保证业务需求都已写测试，也不扫描 Git 忽略的构建/第三方缓存。

(b) launcher 采用三层：无需编译器的构建/生成契约；有编译器的真实 C++ 路径/缓存/退出码/错误框小探针；
完整产物的 import smoke、GUI offscreen、迁移部署及发行包解包启动。本机 Linux 这三层中契约、探针、普通 dist 和 E2E 均真实跑过；
发行包解包与跨平台 GUI 的证据属于明确标注的历史 CI。
尚未覆盖的是本轮 Windows/macOS 实跑、原生平台错误框拦截、完整嵌入解释器所有非零退出/崩溃信号组合、
真实只读挂载、真实桌面交互和硬件通信、完整 PE 卸载压力/内存检测；原因分别是平台/环境、范围与未建立相应故障注入。
这些限制不被 source-text 断言、stub 或绿色步骤结论替代。
