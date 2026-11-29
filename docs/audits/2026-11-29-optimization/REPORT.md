还能优化。主要剩在日志脱敏、质量门禁与测试观测盲区、文档漂移，以及构建器内部边界；没有证据支持重写架构。
推荐先做 5 个小而可核查的改进；未发现已证实的 P0，性能优化暂不排进推荐项。
本轮只读审计，全部报告、源码副本、工具和测量产物位于 `.tmp/optimization-audit/`，没有修改业务代码、配置、依赖 pin 或 CI。

# 审计口径与要求清单

- [x] 核实 cwd、Git 根目录、HEAD、分支和初始状态。
- [x] 八个维度全部给出证据，区分真实问题、候选问题、已达标和未验证。
- [x] 导入图、重复与长度扫描、依赖和体积统计。
- [x] 现有测试、模块覆盖率、最慢 10 个测试、启动尝试。
- [x] 至少 3 处文档契约抽查，安全流程和日志复现。
- [x] 前 5 项、成本、风险、不推荐项、优先级表和最终 Git 对账。

成功标准是完成可核查盘点并保持原工作树不变；不是把所有检查跑成绿色。实测失败和未验证也保留。
本次目标以用户明确给出的 `/home/agent/shared_workspace/pc/py_upper` 为准；没有访问其他项目或 deva。
> 🧠 **From Hindsight memory (Component map)** — 历史页给出了 builder、launcher、app 三层定位，作为检查入口；该页混入 QML 桌面应用和过期测试布局，已按当前源码核对并更正记忆。本文数字和问题均取自本次代码与测量。

未重新查询远端 CI，用户给出的 run 46237981717 仅为基线背景，不能当作本次实跑证据。

## 基线真实输出

命令依次为 `pwd -P`、`git rev-parse --show-toplevel`、`git rev-parse HEAD`、`git status --porcelain`、`git branch --show-current`：
```
/home/agent/shared_workspace/pc/py_upper
/home/agent/shared_workspace/pc/py_upper
50fbd4c195a014623011371f4e748e2cb28796c3
develop
```
第四条命令无输出，初始工作树干净；HEAD 与预期 50fbd4c 一致。原始记录 `baseline.txt`、`status.before`。

## 方法与复现

在仓库根运行以下命令（脚本在本报告同目录，路径均相对仓库根）：
```bash
python -B .tmp/optimization-audit/scan.py
python -B .tmp/optimization-audit/extra.py
python -B .tmp/optimization-audit/prepare.py
python -B .tmp/optimization-audit/run_checks.py
.tmp/optimization-audit/audit-deps/bin/ruff check --isolated --no-cache --select E4,E7,E9,F --output-format json app/src tools tests conftest.py
PYTHONDONTWRITEBYTECODE=1 python -B .tmp/optimization-audit/probes.py
python -B .tmp/optimization-audit/measure.py
```
`prepare.py` 复制 Git 文件和本地 app 配置到审计目录，副本初始化 Git 索引以满足收集契约，没有 commit。
复跑准备会覆盖审计副本，不影响原源码。测试只在副本运行，禁用 bytecode 与 pytest cache，TMPDIR/XDG cache/basetemp/coverage 全部在审计目录。
现有 `.tmp/ci-audit/venv/bin/python` 提供 pytest；仅将 coverage 7.17.5 和 ruff 0.17.6 装入审计目录的 audit-deps，没有 root 安装、没有改项目依赖。安装命令与输出见 tool-install.log，测试精确 argv、cwd、rc 见 checks.json，环境见 run_checks.py。
第一次非 isolated Ruff 受环境配置影响得到 327 条，不作为仓库结论；最终只采用隔离规则扫描 ruff-isolated.json 的 33 条。
AST 导入图包括函数内、条件分支和 TYPE_CHECKING import，不包含动态字符串 import，不把“存在环”推断为启动故障。覆盖率为本次 Python 主进程测量，不包含子进程、C++、打包后的 Cython。

# 1. 架构与解耦

**应用到基座直接导入：已达标（静态范围）。** 98 个受控 Python 文件中，55 个非 vendor 生产模块有 129 条解析到仓库内部的导入边，`app_base_imports=[]`。扫描检查 builder/tools/appbuild/deva/ai_upper 名称。`tests/app/test_app.py:105` 还验证独立应用副本；本次该测试通过。`app/src/main.py:3` 委托 application，未发现两套启动装配并存。

**构建器内部尚有依赖环。** imports.json 可逐边核查，static.json 的 SCC 结果：
```
builder.config → builder.runtime → builder.pbs / builder.manifest → builder.config
builder.verify / builder.application_build / builder.release / builder.package / builder.egg
```
第二行是 SCC 成员集合，不表示按书写顺序逐边相连。关键回边：config.py:714 延迟导入 runtime；application_build.py:1116 延迟导入 egg、:1138 导入 release；release.py:85 从 package 导入私有 `_publish`；package.py:29 导入 verify；egg.py:437 反向取 application_build 的 `_is_current/_mark_current`。
这是真实维护耦合，当前测试未发现由它引发的 ImportError。建议后续修改发布/缓存功能时把已有发布与缓存原语下沉，勿一次性搬模块。P2，约 2–4 人日，需跨平台回归；不列现在前五。

**重复实现：精确扫描已达标，语义重复未证实。** 函数体 AST 相同且长度至少 8 行的重复组 0；连续 4 条语句且合计至少 10 行的精确 AST 重复块 0（extra.log）。不覆盖改名、改常量和跨语言重复。C++ egg reader 与 Python loader 是引导期和运行期不同路径，`tests/tools/test_merged_build.py::test_native_egg_reader_matches_the_python_egg_format` 本次通过；不能据“两套语言”就删掉一套。没有读取 deva 做来源比对，跨仓复制来源未验证。

# 2. 代码质量

**确定的小缺陷：** `tools/builder/verify.py:42` 的返回注解引用未导入的 EggConfig。隔离 Ruff 报 F821；probes.json 用 `typing.get_type_hints(_stage_egg_config)` 复现 `name 'EggConfig' is not defined`。正常执行因延迟注解未失败，属于类型反射/维护缺陷，不是生产启动崩溃。修补约 0.1–0.25 人日。

**长文件/长函数集中在构建器。** static.json 按物理行统计（含注释和空行，不是复杂度或热点）：

| 文件/函数 | 行数 | 位置 |
|---|---:|---|
| tools/builder/application_build.py | 1218 | 文件整体 |
| tools/builder/qt_prune.py | 813 | 文件整体 |
| tools/builder/config.py | 773 | 文件整体 |
| tools/builder/egg_loader.py | 620 | 文件整体 |
| tools/builder/verify.py | 596 | 文件整体 |
| prune | 188 | tools/builder/qt_prune.py:626 |
| _main | 155 | tools/build.py:125 |
| bundle_native_dependencies | 139 | tools/builder/native/bundle.py:177 |
| _checks_for_package | 99 | tools/builder/verify.py:348 |

`wc -l launcher/src/PyUpper.cpp launcher/src/egg_bundles.h` 实测分别 1288、388 行。这些数字支持维护成本评估，不支持性能结论；仅在修改对应行为时拆分阶段函数，拒绝按行数机械拆文件。

**TODO/FIXME/HACK：** `rg -n 'TODO|FIXME|HACK' app/src tools launcher tests` 只有 vendor MemoryModule.c:346 的上游 TODO，见 todos.txt。自有源码未找到该类标记，已达标；不等于没有未完成需求。

**死代码/未使用导出：** F401 共 5 条（测试 3、egg.py:41 的 os 与 :52 的 TAG_SIZE 2 条）；config.py:656 的 major/minor 有 2 条 F841；测试 test_build_tool_compat.py:602 有 F811。可随 lint 接入做最小清理。静态名称引用扫描另列 `run_async`、`add_value_converter`、`platform_tags` 三个未见调用候选（static.json）；前两个明显是扩展接口，不能据此判死或删除。动态 Qt 回调和外部消费者不在静态闭包内，未使用公共导出的确定性结论未验证。

# 3. 依赖与打包

**依赖边界基本已达标，存在小的冗余候选。** tools/requirements.txt 声明旧 Python 的 tomli；实际 tools/builder/compat.py:10 优先 stdlib，失败则使用 vendored tomli，不读取外部 tomli。该 requirements 自称可选，单独安装它对当前解析路径无作用，可取消这条可选安装说明或解释用途；收益小，P2，约 0.25 人日，须旧 Python 回归。

app/pyproject.toml.example:32 的 dependencies=[] 是模板契约；本机忽略配置为 [PySide6]。CI validate.yml:210–213 另填 PySide6/pyserial/bleak/qasync；app/src/mvvm/mvvm_bootstrap.py:93 使用可选 qasync，ci_gui_dependencies.py:14 的 PROBE 明确验证 BLE/串口/异步。这些不能仅因默认窗口没 import 就当冗余删除。Qt binding 由 utils/qt_compat.py 动态加载。

**版本漂移是明确存在的运行策略。** 本机 runtime=3.13.5，受控模板=3.15.2；本机配置与当前模板并不同步。CI 用无 pin 的 `pip install -U` 和 `actions/*@main`（validate.yml:107、257 及 uses），同一提交随时间可能解析不同输入。DEVELOPMENT_GUIDE.md:874 明确说明不固定依赖，不能把当前策略误报为遗漏 pin。优先保存每次解析版本/输入锁并核对产物来源，是否改 pin 属另一个决策，本轮未改。

**本机现有产物实测体积（非本轮重建、不代表远端最新产物）：** sizes.json 通过 Path.stat 汇总非符号链接普通文件的逻辑字节，不是压缩包大小，不把 symlink 重复目标算第二次，不推断磁盘实际占用。

| 树 | 普通文件数 | 逻辑字节 | MiB |
|---|---:|---:|---:|
| dist | 3736 | 189222769 | 180.46 |
| build | 250 | 382569131 | 364.85 |
| runtimes | 3849 | 85087595 | 81.15 |

主要单文件：

| 文件 | 字节 |
|---|---:|
| dist/Upper/site-packages/PySide6/Qt/lib/libicudata.so.73 | 32048400 |
| dist/Upper/runtime/bin/python3.13 | 27395432 |
| dist/Upper/runtime/lib/libpython3.13.so.1.0 | 27370408 |
| dist/Upper/site-packages/PySide6/Qt/lib/libQt6Gui.so.6 | 10931592 |
| dist/Upper/site-packages/PySide6/Qt/lib/libQt6Widgets.so.6 | 8174048 |
| dist/Upper/site-packages/PySide6/Qt/lib/libQt6Core.so.6 | 7570160 |
| dist/Upper/site-packages/PySide6/QtWidgets.abi3.so | 6855296 |

归档 bundle/builder.dat 为 1,135,480 字节；改 egg 加密不可能大幅压缩 189 MB 的整包。ICU、CPython、Qt 是体积主体，但需依赖闭包和 locale/插件需求证据才可删。建议后续针对实际产品配置比较 Qt allowlist、runtime strip 前后体积与 GUI 冒烟；本轮没有对照构建，因此可节省字节数未验证。
launcher/builder 已有裁剪、增量缓存、候选发布流程；现行 validate.yml 已把 ARM64 release 合入单一构建链，TGZ/DEB 分开上传且普通 artifact 排除它们（约 :339、:370、:395）。不重复推荐已做的 CI 产物去重。不建议删 Windows 3.8/x86 腿，兼容价值未被新证据否定。

# 4. 测试

**本轮测试结果：** `532 passed, 6 skipped in 17.31s`，pytest rc=0，外层进程墙钟 18.046s。见 pytest.log、junit.xml、checks.json。coverage 仪表会影响耗时；单轮值不代表历史中位数。6 个 skip 为缺 PySide6、2 个 Windows 限定、2 个未启用 E2E、缺 cc/patchelf/readelf 组合；不是 538 项全部执行通过。

**覆盖统计：** 主进程 Python 行覆盖 4835/6858=70.50%，分支 1435/2488=57.68%；coverage 的行+分支混合指标 67.09%，不能把它写成行覆盖。包含 vendor，总表见下方；C++ 和子进程不计。零覆盖入口不等于没有测试：check_comments 在单独子进程已通过，test_layout 也会子进程收集。当前需要先修覆盖采集边界，再为真实盲区补例。

零/低覆盖重点：input_lock.py 37.3%、toolchain.py 45.3%，风险涉及输入锁和工具链选择；app/main.py、check_app_tests.py、check_comments.py、ci_gui_dependencies.py、ci_release.py、desktop_probe.py 在此采集范围均 0%。GUI 真对象、签名、Windows/macOS 运行与 C++ 完整装载压力仍未在本机验证。建议为输入锁漂移/拒绝路径、离线工具链选择补针对性测试，约 1–2 人日；跨平台/签名另估。

最慢 10 个测试按 JUnit `time` 排序（含各自 setup/teardown，单位秒；pytest durations 的 phase 口径另见日志）：

| 测试 | 秒 |
|---|---:|
| tests.tools.test_cython_dependencies::test_external_include_changes_generated_code | 4.154 |
| tests.tools.builder.test_launcher_deployment::test_native_exit_code_and_no_dialog | 2.290 |
| tests.tools.builder.test_cache_leases::test_native_pruner_preserves_active_cache | 1.731 |
| tests.tools.builder.test_launcher_deployment::test_launcher_uses_loaded_image_even_with_an_unrelated_argv0 | 1.696 |
| tests.tools.test_test_layout::test_disk_modules_match_real_collection | 1.575 |
| tests.tools.test_merged_build::test_native_egg_reader_matches_the_python_egg_format | 0.918 |
| tests.tools.test_build_tool_compat::test_every_source_module_defers_its_annotations | 0.338 |
| tests.tools.test_build_tool_compat::test_build_cli_selects_an_external_app_before_config_load | 0.252 |
| tests.tools.test_build_tool_compat::test_build_cli_documents_the_app_directory_option | 0.221 |
| tests.tools.test_cli_lock_help::test_help_remains_available_while_build_is_locked | 0.217 |

**重复 fixture 与 flaky 风险：** 精确 AST 重复未发现；tests/app/conftest.py 的轻量 fake Qt、test_mvvm_example.py:265/279 的 Qt5/Qt6 装配 fake、test_qt_compat.py:28 的 binding fake 各有不同目标，不强行统一。tests/tools/builder/test_launcher_deployment.py:57 已用 module scope 共享编译；真实 C/Cython 编译占前几名，不建议删掉或 mock 掉换速度。10/30 秒编译/进程超时在受压 CI 有不稳定风险（同文件 :95、memimporter_lifetime.py:104），但本次没有复现 flaky；asyncio.sleep(0) 是让出循环，不当成固定延时问题。未重复运行压力测试，不声称已证明稳定。

# 5. 质量门禁

**已有门禁已达标：** comments.log 输出 `检查 148 个项目文件，发现 0 个问题`；CI 有注释检查、pytest、独立 app、副本/构建/GUI/发行包验证。根收集测试通过。

**缺口：** Git 受控文件及 validate.yml 未发现 Ruff/mypy/pyright/coverage 门禁；此结论只针对本仓库，未访问仓库外组织规则。隔离 Ruff 33 条：
```
{'E731': 4, 'F811': 1, 'E702': 4, 'E701': 1, 'F401': 5, 'E402': 15, 'F841': 2, 'F821': 1}
```
其中 E402 多为先选择 app 再加载 config 的必要顺序（tools/build.py:20–37）；E731/E701/E702 是风格，不进问题推荐。F821 已独立复现，值得先接 F 类规则并对必要动态场景解释豁免，约 0.5–1 人日。不要 `--fix` 全仓，否则可能破坏旧 Python 和启动选择顺序。
类型检查值得在 config/manifest/input_lock 等有稳定输入输出的模块试点，约 1–2 人日；全仓 strict 的成本与误报量未实测，暂不推荐。未运行 mypy/pyright，不能声称具体类型错误数量。只有 EggConfig 注解错误已经验证。

# 6. 性能

**启动已尝试，成功启动耗时未验证。** measure.py 用 perf_counter 记录现有 dist/Upper/Upper 从创建子进程到退出；headless/offscreen，私有 egg/cache/tmp，首轮 0.406729 秒、rc=1，停止后续重复。
错误为 `ImportError: cannot import name QtWidgets`。进一步命令：
```bash
PYTHONDONTWRITEBYTECODE=1 dist/Upper/runtime/bin/python3.13 -I -c 'import sys; sys.path.insert(0,"dist/Upper/site-packages"); from PySide6 import QtWidgets'
```
qt-import.log 显示 `ImportError: libEGL.so.1: cannot open shared object file: No such file or directory`，rc=1。宿主缺依赖，且产物来源与当前 HEAD 的同一性未证实；不是当前源码必然有 bug。遵守本轮不装 root 包，没有补系统库。
startup.json 保存二进制 SHA256、环境、stdout/stderr 和实际秒数。该值是失败退出时长，不是 GUI readiness、首帧、冷启动或热启动。未清 OS 页缓存，未做应用 profiling，CPU/IO/内存热点均为 **未测**。测试编译耗时不能冒充应用热点。不推荐先上懒加载、并行化或改加解密算法；先在完整宿主量测 readiness 分阶段成本，约 0.5–1 人日。

# 7. 文档与可维护性

至少 5 处契约抽查：

| 文档承诺 | 代码证据 | 结论 |
|---|---|---|
| README.md:50 声称 testpaths=tests | pytest.ini 无该项；conftest.py:15 按 Git 归属收集；TEST_LAYOUT.md:1 已写新规则 | **真实漂移**，更正 README |
| README.md:78 禁止 app 导入 builder，按 BUILDER_HOME 找资源 | app/src/utils/paths.py:12、57；AST app_base_imports=[]；独立 app 测试通过 | 已达标 |
| README 加密节声明 MAGIC2、先认证再解密、缓存校验、密钥不保密 | egg_loader.py:101–110、129、:400；egg.py:160 保存 key_hex | 已达标，边界说明准确 |
| README --verify 只静态，--run 提供 GUI | tools/build.py:241–245、run 分支；verify.py 的分离方法 | 已达标 |
| 模板无 dependencies、CI 自行填入 | app/pyproject.toml.example:32；validate.yml:210–243 | 已达标，本地副本应明确区别 |

开发指南齐全，不建议再写同内容的新文档。缺的是可复现审计工具命令、coverage 子进程口径、lint/type-check 的版本兼容豁免说明、运行 GUI 的宿主系统依赖检查。DEVELOPMENT_GUIDE.md:874 与 :996 有相同依赖策略段落，存在同步成本，但单纯去重属文档维护 P2。推荐先改 README 过期一句并链接唯一 TEST_LAYOUT，再补本地验证/环境故障说明，约 0.25–0.5 人日。

# 8. 安全与健壮性

**确认问题：失败日志可泄露 URL 查询参数。** tools/builder/net.py:68、78 原样输出 request.full_url。probes.py mock urlopen 首次失败、随后成功，mock sleep，无真实联网，只用虚构标记：
```
Network request failed for https://example.invalid/input?token=AUDIT_SYNTHETIC_TOKEN: <urlopen error simulated>; retrying in 1s (1/None)
```
probes.json 是原始证据。若将来传签名下载 URL 或含凭据 URL，失败日志会携带它；本轮没有发现或声称泄露真实 token。建议统一隐藏 userinfo/query 中敏感参数，并处理异常字符串、子进程命令的同类回显；补无网络回归。P1，约 0.5–1 人日。

**加解密边界已达标。** 这是随程序内嵌可恢复密钥的混淆封装，不是秘密存储/授权。egg_loader.py:108 使用 compare_digest 验证标签再解密；成员路径拒绝绝对路径、点段、盘符和 ADS（:129）；test_egg.py:407 路径攻击回归本次通过。egg.py:160 的 staging 明文 key_hex 是已记录设计，需要限制构建证据暴露，不能宣传端到端保密。未对整个密码方案做形式化安全证明，未审计真实签名证书。

**异常处理：** 自有生产 Python bare except=0（已达标）；仅 pass 的具名 handler 共 9 处，列表见 static.json。base_view.py:132 为 Qt disconnect 清理，fs.py:212 忽略不存在文件，net.py:48 回退非法 Retry-After，pbs/runtime 的 cache 解析失败回退均有场景，不能把每条都报成吞业务错误。egg_loader.py:162 忽略 chmod 失败仍返回缓存目录，是可检查有效权限的加固候选；尚无可利用权限越界复现，P2，约 0.5–1 人日。

**日志绝对路径确实存在。** tools/build.py:67、76–81 输出 app/SDK/runtime/toolchain；启动 traceback 也有二进制绝对路径。对本地诊断有用，公开上传时应脱敏，不能直接认作密钥泄露。未读取用户凭据库或真实配置秘密，也未对历史发布日志做全面扫描；“从未泄露真实密钥”未验证。

**等待策略：** net.py:18–19、54 默认无限 timeout/retries，fs.py:39 的 busy 重试默认无限。网络长期故障/Windows 文件占用时可能久等，是可用性边界，源码和契约明示，不擅自改默认。需要无人值守场景可利用现有 HTTP 环境参数和外层任务时限；本次没有无限等待故障实测，不作为性能热点。

# 风格偏好（不进入推荐项）

- 全量排序 import、统一 lambda/def、强制拆短文件、全仓 formatter。
- 为消灭类型提示旧写法而升级 Python 最低版本。
- 把不同目的 fake Qt 合并为万能 fixture。
- 单纯因 Python/C++ 双实现而统一 egg reader。

# 推荐现在做的前 5 项

1. 下载/命令错误日志脱敏并加合成凭据回归：有可重复的泄露路径，成本小。
2. 修正 EggConfig 未定义注解，并接入范围明确的 F 类 lint：已有真实 NameError，先把轻量门禁落地。
3. 补输入锁/工具链分支测试与子进程覆盖采集：先分清漏采集和真盲区，再加覆盖目标；保留真实编译回归。
4. 修正文档收集规则，补本地验证和 GUI 宿主依赖说明：马上减少误用和错误验收。
5. 在具备 libEGL 的宿主建立启动基线与产物来源记录：当前成功启动证据缺失，先测再决定性能改动。

工时均是单人熟悉仓库后的规划估计，不是测量值；包含针对性验证，不含跨平台机器排队。前五约 2.75–5.5 人日，不构成实施承诺。

# 不建议做的项

- 不重写 MVVM/打包器或一次性消灭全部导入环：当前 app 边界通过，收益不足以覆盖跨平台回归风险。
- 不删除 Windows 3.8/x86 或弱化 C++/Cython 编译测试：这会削弱已定义支持范围，未证明冗余。
- 不强制依赖 pin、不删除 CI 的 serial/BLE/qasync：前者是现行策略，后者有明确能力验证用途。
- 不凭体积删 ICU/Qt/runtime、不换加密算法追求瘦身：缺依赖闭包和前后构建证据。
- 不立即全仓 strict typing、不因 33 条 Ruff 就做全量 autofix：其中含有意的初始化顺序和风格规则。
- 不建立第二套 C++ 测试框架只为目录整齐：现有 pytest 编译探针已经实际运行，先补真实平台覆盖。

# 模块覆盖率附表

行覆盖按 covered_lines/num_statements；无可执行语句标 N/A。完整分支和 missing_lines 见 coverage.json。0% 不自动等于未测试，详见第 4 节。

| 模块 | 覆盖行/语句 | 行覆盖 |
|---|---:|---:|
| app/src/application.py | 33/35 | 94.3% |
| app/src/main.py | 0/3 | 0.0% |
| app/src/mvvm/__init__.py | 3/3 | 100.0% |
| app/src/mvvm/async_lifecycle.py | 49/51 | 96.1% |
| app/src/mvvm/core/__init__.py | 4/4 | 100.0% |
| app/src/mvvm/core/base_view_model.py | 43/47 | 91.5% |
| app/src/mvvm/core/command.py | 61/83 | 73.5% |
| app/src/mvvm/core/observable.py | 34/41 | 82.9% |
| app/src/mvvm/models/__init__.py | 3/3 | 100.0% |
| app/src/mvvm/models/about_model.py | 17/17 | 100.0% |
| app/src/mvvm/models/base_model.py | 54/87 | 62.1% |
| app/src/mvvm/mvvm_application.py | 66/66 | 100.0% |
| app/src/mvvm/mvvm_bootstrap.py | 48/79 | 60.8% |
| app/src/mvvm/services/__init__.py | 2/2 | 100.0% |
| app/src/mvvm/services/greeting.py | 3/3 | 100.0% |
| app/src/mvvm/view_models/__init__.py | 2/2 | 100.0% |
| app/src/mvvm/view_models/main_vm.py | 43/43 | 100.0% |
| app/src/mvvm/views/__init__.py | 2/2 | 100.0% |
| app/src/mvvm/views/about_window.py | 34/34 | 100.0% |
| app/src/mvvm/views/base_view.py | 88/99 | 88.9% |
| app/src/mvvm/views/main_window.py | 45/45 | 100.0% |
| app/src/utils/__init__.py | 0/0 | N/A |
| app/src/utils/paths.py | 58/68 | 85.3% |
| app/src/utils/qt_compat.py | 67/73 | 91.8% |
| tools/__init__.py | 0/0 | N/A |
| tools/build.py | 162/213 | 76.1% |
| tools/builder/__init__.py | 0/0 | N/A |
| tools/builder/_vendor/__init__.py | 0/0 | N/A |
| tools/builder/_vendor/tomli/__init__.py | 3/3 | 100.0% |
| tools/builder/_vendor/tomli/_parser.py | 66/488 | 13.5% |
| tools/builder/_vendor/tomli/_re.py | 16/36 | 44.4% |
| tools/builder/_vendor/tomli/_types.py | 5/5 | 100.0% |
| tools/builder/appdir.py | 28/30 | 93.3% |
| tools/builder/application_build.py | 478/642 | 74.5% |
| tools/builder/compat.py | 4/6 | 66.7% |
| tools/builder/config.py | 319/407 | 78.4% |
| tools/builder/egg.py | 186/239 | 77.8% |
| tools/builder/egg_loader.py | 341/422 | 80.8% |
| tools/builder/fs.py | 93/110 | 84.5% |
| tools/builder/input_lock.py | 28/75 | 37.3% |
| tools/builder/manifest.py | 56/74 | 75.7% |
| tools/builder/native/__init__.py | 0/0 | N/A |
| tools/builder/native/bundle.py | 138/202 | 68.3% |
| tools/builder/native/deps.py | 198/297 | 66.7% |
| tools/builder/native/inspect.py | 148/158 | 93.7% |
| tools/builder/net.py | 73/92 | 79.3% |
| tools/builder/package.py | 177/214 | 82.7% |
| tools/builder/pbs.py | 204/282 | 72.3% |
| tools/builder/qt_prune.py | 366/394 | 92.9% |
| tools/builder/release.py | 99/117 | 84.6% |
| tools/builder/runtime.py | 113/180 | 62.8% |
| tools/builder/toolchain.py | 106/234 | 45.3% |
| tools/builder/trim.py | 196/213 | 92.0% |
| tools/builder/verify.py | 277/331 | 83.7% |
| tools/builder/wheels.py | 196/297 | 66.0% |
| tools/check_app_tests.py | 0/60 | 0.0% |
| tools/check_comments.py | 0/33 | 0.0% |
| tools/ci_gui_dependencies.py | 0/25 | 0.0% |
| tools/ci_release.py | 0/47 | 0.0% |
| tools/desktop_probe.py | 0/42 | 0.0% |

# 优先级表

按收益优先、同收益下风险较低/工作量较少者优先；P0=已确认紧急风险，P1=近期推荐，P2=按需要推进。未发现证据足够的 P0。

| 顺序/级别 | 项目 | 收益 | 风险 | 工作量（估计） |
|---|---|---|---|---|
| 1 / P1 | 日志敏感 URL/错误回显脱敏 | 高：关闭可复现的信息暴露路径 | 低，需保留可诊断信息 | 0.5–1 人日 |
| 2 / P1 | EggConfig 注解 + 最小 F 类 lint | 高：发现测试没挡住的静态缺陷 | 低至中，保留导入时序/兼容约束 | 0.5–1 人日 |
| 3 / P1 | input_lock/toolchain 测试与子进程覆盖 | 高：减少关键构建路径盲区 | 中，不能把采集变动当真实退步 | 1–2 人日 |
| 4 / P1 | README 收集规则与环境说明 | 中：减少错误操作与验收 | 低 | 0.25–0.5 人日 |
| 5 / P1 | 完整宿主启动基线与产物来源记录 | 中：让性能决策有依据 | 低，无需先改业务 | 0.5–1 人日 |
| 6 / P2 | 配置/manifest/input_lock 类型检查试点 | 中：提前约束接口漂移 | 中，旧解释器与动态 Qt 需隔离 | 1–2 人日 |
| 7 / P2 | 按功能修改下沉发布/缓存原语 | 中：降低跨层维护耦合 | 中高，跨平台回归 | 2–4 人日 |
| 8 / P2 | 验证缓存实际权限失败处理 | 中：加强缓存可信边界 | 中，兼容文件系统行为 | 0.5–1 人日 |
| 9 / P2 | 清理可选外部 tomli 安装说明 | 低：少装无效依赖 | 低，需旧 Python 验证 | 0.25 人日 |
| 10 / P2 | 按产品 Qt/runtime 体积对照实验 | 收益待测，有大文件证据无节省证据 | 中高，不能破坏闭包 | 1–2 人日 |

# 最终只读对账与报告路径

命令：`git status --porcelain`；最终输出：
```text
```
空输出，与开工完全一致；没有 commit、push、tag、修改业务/配置/依赖/CI。本轮源码副本和工具均为审计中间产物，位于唯一授权目录。
报告：`/home/agent/shared_workspace/pc/py_upper/.tmp/optimization-audit/REPORT.md`。
主要证据：baseline.txt、static.json、imports.json、duplicate-blocks.json、ruff-isolated.json、sizes.json、checks.json、pytest.log、junit.xml、coverage.json、startup.json、qt-import.log、probes.json、comments.log、status.before/status.after；生成与复现脚本同目录。
