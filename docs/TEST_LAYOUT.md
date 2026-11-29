# 当前测试布局与迁移结果

上一轮迁移起点：develop，`9d3733d02698873bbd7455c794858dee6c1b3ede`。本轮独立自测修正起点：`13e8c4389cfe93962f1c5c8592a7c5da04366b57`，工作树干净。
仓库：`/home/agent/shared_workspace/pc/py_upper`；origin 保持 `git@github.com:upper-endcomputer/py_upper.git`。

本说明取代历史文档中的测试分目录决策。`APP_LAYER_AUDIT.md`、`APP_LAYER_DESIGN.md`、`APP_LAYER_RESULT.md`、`APP_LAYER_VERIFICATION.txt` 保留原文，不能作为当前测试布局说明。

## 验收清单

- [x] 根 tests 全部迁移，无转发、软链接或重复收集。
- [x] 唯一 app/tests/conftest.py，保留假 Qt helper 和固定相邻源码路径。
- [x] 完整旧新映射、路径/导入/数据审计，上一轮迁移测试 AST 不变；本轮 25 个模块仅新增基座门禁，剔除该调用后 AST 与 13e8c43 一致。
- [x] pytest、CI、编辑器、活跃文档与维护索引同步。
- [x] 全量测试、Qt offscreen、独立 app 实测及原始输出；文档门禁见下方提交记录。
- [x] 上一轮迁移提交 e338772 / 13e8c43；本轮最终状态记录见 `.tmp/app-selftest/final-state.txt`。

## 布局与合并方法

所有 32 个测试模块直接位于 `app/tests/`，另有唯一 conftest。24 个构建器模块与 1 个跨层集成模块由根 tests/tools 迁入，原 7 个应用测试模块保留。没有辅助模块或数据文件需要搬迁；根 tests 残留的字节码缓存检查后移除。

从 `tests/tools/*.py` 到 `app/tests/*.py` 均距仓库根两层，所有 `Path(__file__).parents[2]` 保持有效；资源自身的 parents 运算不改。文件名无冲突，已有 `_app` 后缀保留。未发现 `from tests.xxx` 或 scripted_transport；从仓库根实跑验证导入。

根 conftest 只有 sys.path 初始化，没有 fixture。先用 git mv 搬入唯一目标，再合并原应用 conftest：APP 固定为当前文件的 parents[1]，ROOT 为 APP.parent；依次加入 ROOT、ROOT/tools、APP/src，源码优先。不 import appbuild，不读取 APPBUILD_APP_DIR；原 install_fake_binding helper 完整保留，无同名 fixture 冲突。

## 配置与文档

- app/pytest.ini：权威配置 testpaths=tests；根 pytest.ini：最小入口 testpaths=app/tests。
- validate.yml：兼容性、全量单元、显式 E2E 步骤全部改为 app/tests 下路径，断言和平台矩阵不变。
- .vscode/settings.json：pytestArgs 仅 app/tests；extraPaths 包含应用 src、工具目录、仓库根。
- README：删除两处测试目录隔离描述，明确完整测试包含基座回归。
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

## 独立 app 自测修正（取代上一轮验收结论）

上一轮“接受独立 app 收集失败、不加 skip”的结论作废。当前 app/pytest.ini 是权威配置，testpaths=tests；根 pytest.ini 仅保留 testpaths=app/tests 的入口，避免裸 pytest 扫描其他目录。两份配置没有重复断言、marker 或行为选项。

25 个基座/集成模块在任何基座 import 前调用 conftest.require_base；只有相邻仓库 tools/appbuild 不存在时，使用 allow_module_level=True 的明确跳过。7 个应用测试模块不调用这个门禁。完整仓库门禁不触发，不新增 skip。没有捕获任意 ImportError，也不会把存在基座但导入损坏的错误隐藏成 skip。

基座回归仍依赖工具、launcher 源码和仓库配置；独立 app 中这些模块不适用。若复制了 tools/appbuild 却缺失其他基座文件，测试仍会报错而非掩盖不完整仓库。构建测试与应用测试同目录的归属耦合仍存在，但不会阻断独立应用自测。

### 16 个原始收集错误的精确分类

实测直接原因全部为 ModuleNotFoundError: appbuild，以下是模块级导入清单（包括首次失败之后尚未执行的同类导入）。launcher 或仓库配置不是这 16 项的直接收集错误。

| 模块 | 模块级基座导入 | 直接原因 |
|---|---|---|
| test_audit_regressions.py | `from appbuild import net`; `import appbuild.package`; `from appbuild.runtime import safe_extract` | 缺失 appbuild，导入期失败 |
| test_cli_lock_help.py | `from appbuild.fs import workspace_lock` | 缺失 appbuild，导入期失败 |
| test_config.py | `from appbuild.config import TARGETS, runtime_spec` | 缺失 appbuild，导入期失败 |
| test_cython_dependencies.py | `from appbuild import application_build` | 缺失 appbuild，导入期失败 |
| test_e2e_local.py | `from appbuild.compat import tomllib`; `from appbuild.config import host_target`; `from appbuild.native.bundle import ad_hoc_sign`; `from appbuild.native.deps import _system_dependency`; `from appbuild.native.inspect import native_files`; `from appbuild.toolchain import resolve_toolchain` | 缺失 appbuild，导入期失败 |
| test_egg.py | `from appbuild import egg`; `from appbuild import egg_loader`; `from appbuild.egg import DEFAULT_KEY_HEX, EGG_DIR, EGG_META_NAME, EGG_NAME, EggConfig, application_files, egg_authenticated, egg_config, egg_loader_source, pack_egg, read_egg_members, read_egg_manifest, read_egg_meta, remove_packed_files, write_egg_meta`; `from appbuild.egg_loader import MAGIC2, MANIFEST_NAME, BuiltinSubmoduleFinder, EncryptedEggImporter, egg_tag, install, keystream_xor, open_egg` | 缺失 appbuild，导入期失败 |
| test_incremental_build.py | `from appbuild import application_build`; `from appbuild.config import TARGETS`; `from appbuild.toolchain import Toolchain` | 缺失 appbuild，导入期失败 |
| test_manifest.py | `from appbuild.config import RuntimeSpec, TARGETS`; `from appbuild.manifest import build_manifest, canonical_json, manifest_hash, validate_manifest` | 缺失 appbuild，导入期失败 |
| test_merged_build.py | `from appbuild import application_build, verify`; `from appbuild.config import TARGETS`; `from appbuild.egg import EggConfig, pack_egg`; `from appbuild.toolchain import Toolchain` | 缺失 appbuild，导入期失败 |
| test_native_deployment.py | `from appbuild.config import TARGETS`; `from appbuild import egg`; `from appbuild.native import bundle, deps` | 缺失 appbuild，导入期失败 |
| test_optimization_fixes.py | `from appbuild import package, application_build`; `from appbuild.config import TARGETS` | 缺失 appbuild，导入期失败 |
| test_package.py | `from appbuild.config import TARGETS, project_version`; `from appbuild.package import write_release_manifest` | 缺失 appbuild，导入期失败 |
| test_qt_prune.py | `from appbuild.config import TARGETS`; `from appbuild.qt_prune import QT_COMPAT_MODULE, _qt_module_of, prune, used_qt_modules` | 缺失 appbuild，导入期失败 |
| test_release.py | `from appbuild import release`; `from appbuild import package`; `from appbuild.config import TARGETS` | 缺失 appbuild，导入期失败 |
| test_startup_bytecode.py | `from appbuild import package`; `from appbuild.config import TARGETS` | 缺失 appbuild，导入期失败 |
| test_trim.py | `from appbuild.trim import TrimPolicy, trim_tree` | 缺失 appbuild，导入期失败 |


另外 9 个基座模块：test_app_contract（应用/构建配置交叉）、test_build_tool_compat（工具、launcher、CI、编辑器配置）、test_cache_leases（launcher C++）、test_doctor（工具 CLI）、test_launcher_deployment（launcher 源码）、test_memimporter_lifetime（原生 C 源码）、test_pbs（工具内部导入）、test_verify（工具内部导入）、test_wheels（工具内部导入）。它们未在前一次收集时失败，但也不属于可独立执行的应用测试，因此同样受基座门禁控制。

### CI 结论与新增覆盖

原有三处 pytest 路径适配当前布局，不是路径写错；原先没有校验只复制 app 的能力，属于 CI 覆盖缺口。新增 tools/check_app_tests.py 并接入 validate.yml 的 native-integration 作业：复制 app 至仓库 .tmp 临时目录，不复制 tools/launcher，运行 pytest -q -rs 并解析 JUnit，要求退出 0、错误/失败 0、passed > 0。打印全部 skip 原因。相同新门禁对改动前 app 副本失败，对当前 app 成功。

原有三个调用保持原命令，无须 -c：显式 app/tests 参数会发现 app/pytest.ini；根裸调用由根最小入口限定收集。CI 的配置建立步骤仍在测试前执行。

### 验证与提交

原始命令、环境、汇总与退出码见 TEST_LAYOUT_VERIFICATION.txt。本轮未修改历史 APP_LAYER 审计文档；旧迁移映射仍保留在上方。

### 本轮实测汇总

| 位置/命令（同一 Python 3.13.5 与绝对依赖环境） | passed | skipped | exit |
|---|---:|---:|---:|
| 仓库根 `python -m pytest` | 512 | 4 | 0 |
| 仓库根 `python -m pytest app/tests -q` | 512 | 4 | 0 |
| 仓库根 `python -m pytest app/tests/test_config.py -q` | 14 | 0 | 0 |
| `cd app && python -m pytest` | 512 | 4 | 0 |
| 只复制 app，进入副本 `python -m pytest` | 62 | 25 | 0 |
| 新 CI 门禁检查改动前 app | 0 | 0 | 2（16 个收集错误） |
| 新 CI 门禁检查当前 app | 62 | 25 | 0 |
| 原 CI 兼容性命令（前/后） | 108 / 108 | 2 / 2 | 0 / 0 |
| 原 CI 单元命令（前/后） | 512 / 512 | 4 / 4 | 0 / 0 |

独立 app 的 25 skipped 按“模块”计数，完整仓库的 4 skipped 按“用例”计数；二者不能相减。62 个真实应用用例分布为 test_app 7、test_async_lifecycle 3、test_audit_regressions_app 8、test_mvvm 11、test_mvvm_example 19、test_optimization_fixes_app 2、test_qt_compat 12，全部执行通过。

完整仓库仍为 512/4；四项原有跳过是 Windows 特性两项、未显式开启的 E2E 两项。本轮没有任何额外 skip。CI 显式 E2E 的执行情况单独记载。

临时移走根配置在真实仓库进行 --collect-only 实验（保留全部 .tmp 副本），实测 516 tests collected / exit 0，没有重复收集；当前 pytest 默认忽略隐藏目录。不能将潜在风险说成本机已发生的错误。仍保留最小根入口，显式限定 app/tests，避免未来非隐藏目录或默认递归规则改变造成收集范围漂移。最终根裸跑同样只收集 516 项。

文档门禁：检查 144 个跟踪文件，发现 0 个问题，退出 0。本机验证覆盖 Linux ARM64，不冒充 GitHub 远程矩阵已执行。

Qt offscreen：`APPBUILD_HEADLESS=1 QT_QPA_PLATFORM=offscreen python app/src/main.py` 输出 `GUI OK offscreen`，退出 0。修改后原 CI 显式 E2E：`APPBUILD_E2E=1 python -m pytest app/tests/test_e2e_local.py -q` 为 3 passed / exit 0（115.24s）。

本轮只改测试门禁、配置、CI 检查及活跃文档，没有修改应用源码、构建器实现、原生启动器或既有测试断言。

旧提交 detached 13e8c43 的原 CI 三条命令已独立实跑：兼容性 108 passed / 2 skipped（2.58s），单元 512 passed / 4 skipped（16.87s），显式 E2E 3 passed（107.48s），退出码全部 0。与修改后结果一致。CI 的原命令没有路径错误；缺陷是遗漏独立 app 自测覆盖，本轮已补齐。
