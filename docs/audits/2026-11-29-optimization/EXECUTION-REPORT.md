# 五项优化执行报告

五项已按顺序完成并各作一个本地提交；最终 555 passed / 6 skipped，注释检查 153 文件、0 问题。
成功启动已实测，但必须区分现有产物总时长与当前源码分阶段探针；现有产物与当前 HEAD 同一性不可证。

## 范围与基线

仅操作 `/home/agent/shared_workspace/pc/py_upper`，develop，开工 HEAD `50fbd4c195a014623011371f4e748e2cb28796c3`，工作树为空。
已重读 REPORT.md。未访问或修改 deva/pc/ai_upper，未 push、tag、改 remote；未安装 root 包、改已有依赖 pin、升级最低 Python、删除兼容腿或真实编译回归、改变加解密算法。
新增固定 Ruff 0.17.6 仅用于用户明确授权的单 job lint。coverage 7.17.5 安装在仓库内已有 `.tmp/ci-audit/venv`，不属于应用运行时依赖。
历史 Hindsight 页含其他应用与旧提交内容，未使用其性能/测试数字作本轮证据。

## ① 日志敏感信息脱敏 — 已完成

**问题：** 原 net.py:68/78 将完整 request.full_url 和异常文本输出。上一轮 probes.json 的虚构 token 泄露复现保留不覆盖。

**清单：** 修改前 `rg -n 'print\(|raise .*Error|logging\.' tools -g '*.py'` 输出保存在 log-inventory.txt；最终 `git grep -n -E 'print\(|logger\.|logging\.|raise .*Error' -- '*.py' '*.cpp' '*.h'` 保存在 full-diagnostics-inventory.txt。
人工核对的风险位置是 net 请求与异常、application_build/wheels/egg 的命令行、build CLI 错误、toolchain/pbs 的 URL、release/native 的外部错误文本、CI 两个脚本转发的 stdout。应用 MVVM 本身没有网络 URL/命令回显链。

**改动：** tools/builder/diagnostics.py:12 统一 redact，隐藏 userinfo 及 token/secret/password/credential/signature/api-key/authorization/egg-key 类查询参数和命令选项，保留 host/path/参数名及非敏感查询。
net.py:70/80、build.py:275/278 等边界调用；命令实际执行参数和最终异常对象不改变。完整修改位置可用 `git show --stat 92b9073` 和 `git show 92b9073 -- tools` 核查。
新增 tests/tools/test_diagnostics.py:14、23：URL 用户信息、查询、CLI 选项、HTTP/URL 错误、重试成功/最终失败参数化，mock urlopen 与 sleep，无联网。

**验证：**
```bash
PYTHONDONTWRITEBYTECODE=1 .tmp/ci-audit/venv/bin/python -m pytest tests/tools/test_diagnostics.py -q -p no:cacheprovider --basetemp=.tmp/optimization-audit/step1-tmp
# 5 passed in 0.07s
PYTHONDONTWRITEBYTECODE=1 .tmp/ci-audit/venv/bin/python -m pytest tests/tools/test_build_tool_compat.py tests/tools/test_diagnostics.py -q -p no:cacheprovider --basetemp=.tmp/optimization-audit/s1-regression
# 99 passed, 2 skipped in 1.92s
```
原始 step1.log、s1-regression.log。before 含 AUDIT_TOKEN 等秘密，after 测试断言日志不含任何 AUDIT_ 值，仍含 `example.invalid/input?token=***&api_key=***&page=2`；请求调用 2 次、sleep 1 次、失败抛出原对象。没有修改重试次数和默认等待策略。

**commit：** `92b9073`。
**残留边界：** 这是已识别 URL/CLI 凭据的诊断脱敏，不是任意自由文本秘密识别；调用者持有的原异常与执行参数仍含原值，不应直接公开其 traceback。外部程序自身继承 stdout 的原始输出不受此函数全局拦截；不声称所有第三方程序永不输出秘密。

## ② EggConfig 注解与最小 lint — 已完成

**问题→改动：** verify.py:20 导入 EggConfig，修复 :42 延迟注解；egg.py 删除 os/TAG_SIZE；config.py:656 保留 int 解析校验但不建立无用 major/minor；三处测试删无用 import；test_build_tool_compat.py 去掉被本地 APP 覆盖的导入，保留测试逻辑。
`.github/workflows/validate.yml:35` 在 scope job 安装 ruff==0.17.6 并运行 `ruff check --isolated --select E9,F app/src tools tests conftest.py`，仅一次、现有 required 已依赖 scope，不增加矩阵腿。

**验证：**
```bash
.tmp/optimization-audit/audit-deps/bin/ruff check --isolated --no-cache --select E9,F app/src tools tests conftest.py
# All checks passed!
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools python -B -c 'import typing; from builder.verify import _stage_egg_config; print(typing.get_type_hints(_stage_egg_config))'
# {'return': <class 'builder.egg.EggConfig'>}
.tmp/optimization-audit/audit-deps/bin/ruff check --isolated --select E9,F .tmp/optimization-audit/lint-negative.py
# F821 Undefined name AUDIT_UNDEFINED_NAME; Found 1 error.; negative_rc=1
```
临时文件包含 `print(AUDIT_UNDEFINED_NAME)`，不在受控源码中。step2-lint.log、step2-annotation.log、step2-negative.log 均保留原文。
`pytest tests/tools/test_test_layout.py tests/tools/test_verify.py`：16 passed in 1.93s，见 step2-tests.log。
before 最小 E9,F 存在 9 条问题（F401=5、F841=2、F811=1、F821=1），after=0；类型反射从 NameError 到正确类型。

**commit：** `fecd314`。
**兼容/风险：** Ruff 是开发工具二进制，不进入 Python 3.8–3.13 runtime；E402 有 app 选择先于 config 导入的必要时序，E7xx 为此轮无关风格，所以不纳入。没有修改旧版本矩阵。远端 CI 未运行（本轮禁止 push）；本机不能声称全部旧 Python 已实跑。全仓 mypy/pyright 未新增。

## ③ 输入锁、工具链与子进程覆盖 — 已完成

**先识别口径：** 新增 .coveragerc:1（branch/parallel/patch=subprocess）。初次 `--target` + PYTHONPATH 的工具安装不执行 coverage 启动 .pth，虽能运行主 coverage，不能算已采集子进程。已改为在现有仓库内虚拟环境正常安装 coverage；安装证据 coverage-install.log。
官方依据：[Coverage subprocess](https://coverage.readthedocs.io/en/latest/subprocess.html)。隔离解释器、清空环境、其他 runtime 和 C++/Cython 不自动计入。

同口径 before/after 都用 .coveragerc、相同虚拟环境、同一生产源码：before 排除新增 test_input_lock_toolchain 的执行（仍参与收集），after 执行全部；命令完整 argv 在 coverage-before/commands.json 与 coverage-after/commands.json。

```bash
python -B .tmp/optimization-audit/coverage-run.py before
python -B .tmp/optimization-audit/coverage-run.py after
# 两轮 coverage run / combine / json 均 rc=0
```

**改动：** tests/tools/test_input_lock_toolchain.py 增加 18 个参数化用例：输入锁正常往返、其他目标保留、格式/Python/目标拒绝、wheel 内容/集合/runtime/sdk/requirements/manifest 漂移；真实 OS 锁冲突与释放；busy 文件等待重试；离线 Linux 工具链选择/缺编译器拒绝及跨宿主拒绝。
input_lock 本身没有“等待”实现，工作区锁按现有契约非阻塞拒绝；等待测试放在 fs._housekeeping 的占用重试，不伪造锁等待需求。未改变真实 C/Cython 回归的编译行为。

**同口径 before/after：**

| 范围 | before 行覆盖 | after 行覆盖 | before 分支覆盖 | after 分支覆盖 |
|---|---:|---:|---:|---:|
| tools/builder/input_lock.py | 28/75 (37.33%) | 71/75 (94.67%) | 4/40 (10.00%) | 35/40 (87.50%) |
| tools/builder/toolchain.py | 124/235 (52.77%) | 132/235 (56.17%) | 31/100 (31.00%) | 39/100 (39.00%) |
| TOTAL | 4897/6888 (71.09%) | 4948/6888 (71.84%) | 1456/2492 (58.43%) | 1495/2492 (59.99%) |

旧报告 toolchain 45.3% 仅主进程；此轮启用真正子进程采集后 before=52.77%，这部分是漏采集恢复，不冒充补测试收益。

**六个零覆盖入口核对：** 主全量测试即使启用采集，以下六项仍是 0%；不是 patch 自动执行了它们。再用相同采集配置、独立数据集启动 check_comments/check_app_tests 子进程，以证明钩子工作，未合入 before/after 抬高数字。

| 模块 | 原主进程审计行覆盖 | 本次全量子进程口径 | 单独入口探针行覆盖 |
|---|---:|---:|---:|
| tools/check_comments.py | 0% | 0.00% | 87.88% |
| tools/check_app_tests.py | 0% | 0.00% | 85.00% |
| tools/ci_gui_dependencies.py | 0% | 0.00% | 0.00% |
| tools/ci_release.py | 0% | 0.00% | 0.00% |
| tools/desktop_probe.py | 0% | 0.00% | 0.00% |
| app/src/main.py | 0% | 0.00% | 0.00% |

单独入口探针：child-coverage.py 以 subprocess.run 启动两个真实工具，coverage-entrypoints/run.log、combine.log、coverage.json 保存证据。check_comments=87.88%、check_app_tests=85.00%，证明由真实执行恢复覆盖。其余 4 项本轮覆盖采集仍未覆盖；不能把源码启动 harness 的调用视为 app/main.py 命中，也不能为覆盖数字空跑 CI 安装器或把 offscreen 冒充 desktop_probe 的真实桌面。

新增测试名称及耗时（最终无 coverage 全量 JUnit，含 setup/teardown）：

| 用例 | 秒 |
|---|---:|
| test_lock_roundtrip_preserves_other_target | 0.003 |
| test_lock_rejects_contract_drift[format-0-Unsupported lock format] | 0.002 |
| test_lock_rejects_contract_drift[python-0-Python/runtime] | 0.002 |
| test_lock_rejects_contract_drift[targets-value2-not present] | 0.002 |
| test_lock_rejects_input_drift[wheel-checksum] | 0.002 |
| test_lock_rejects_input_drift[set-wheel set] | 0.002 |
| test_lock_rejects_input_drift[runtime-runtime mismatch] | 0.002 |
| test_lock_rejects_input_drift[sdk-cached PBS sdk] | 0.002 |
| test_lock_rejects_input_drift[requirements-requirements] | 0.002 |
| test_lock_rejects_input_drift[manifest-manifest checksum] | 0.002 |
| test_workspace_lock_rejects_contention_and_releases | 0.001 |
| test_busy_file_wait_retries_then_succeeds | 0.001 |
| test_toolchain_rejects_cross_host[windows-Linux-Windows/MSVC] | 0.001 |
| test_toolchain_rejects_cross_host[macos-Linux-macOS build host] | 0.001 |
| test_toolchain_rejects_cross_host[linux-Darwin-Linux build host] | 0.001 |
| test_linux_offline_selection_and_missing_compiler[arm64-True] | 0.001 |
| test_linux_offline_selection_and_missing_compiler[x86_64-True] | 0.001 |
| test_linux_offline_selection_and_missing_compiler[arm64-False] | 0.001 |

**commit：** `6e9396a`。残留风险：跨平台真机/E2E/签名不由这些 mock 选择测试代替；六个入口的执行集合不同，附加探针数字不可混入全量基线。

## ④ README 与开发说明 — 已完成

**问题→改动：** README.md:50 去掉错误 testpaths 声明，链接唯一 TEST_LAYOUT；DEVELOPMENT_GUIDE.md:874 附稳定 dependency-policy 锚点，:998 重复段落改引用；末尾新增本地 pytest/lint/coverage 命令、子进程 .pth 陷阱、口径、旧 Python 兼容与类型检查边界、libEGL 等检查和无 root 解包方法。

**验证：** `rg -n '依赖声明不固定 pip|依赖解析策略见|testpaths = tests|唯一权威' README.md docs/DEVELOPMENT_GUIDE.md`，原始 step4-doc-check.log。开发指南同一策略正文 2 处→1 处+1 引用；README 错误 testpaths 声明 1→0。`python tools/check_comments.py`：152 文件、0 问题（当时），step4-comments.log。
**commit：** `2059989`。未新增第三份依赖策略文档。文档里的 Python3.13 runtime 路径注明按实际产物调整；type-check 未冒充已接入。

## ⑤ 无 root 成功启动与来源 — 已完成（明确测量边界）

**before：** 旧 startup.json 是缺 libEGL.so.1 的失败尝试，rc=1，不能用其 0.407 秒作为成功基线。
**处理：** 本仓库已有解包库 `.tmp/builder-rename/archive/build/optimization-check/system-libs/extracted/usr/lib/aarch64-linux-gnu/libEGL.so.1`；仅对被测进程设置 LD_LIBRARY_PATH，无 root 安装、不改 dist。方法是复用既有本地解包库，未重新下载该库，历史下载来源本轮未验证，实际字节哈希已记录。

**新增：** docs/benchmarks/startup.py:1，使用 perf_counter，每模式 6 次（首次 1、重复 5），保存 stdout/stderr/rc、完整 argv/env、SHA256、统计及来源。
```bash
PYTHONDONTWRITEBYTECODE=1 python -B docs/benchmarks/startup.py  --library-dir .tmp/builder-rename/archive/build/optimization-check/system-libs/extracted/usr/lib/aarch64-linux-gnu  --output .tmp/optimization-audit/startup-success --runs 6
```
原始 startup-success/startup.json、startup-success.log；产物每次 `GUI OK offscreen`、rc=0，源码探针每次可见主窗口并处理事件、rc=0。
**分开口径：** packaged_total 是既有 C++ launcher/egg 成品从创建到退出的总时长；source_phases 是当前源码配合同一产物 runtime/PySide6 的可观测阶段，不声称给既有二进制内部做了完整 profiling。interpreter_ready 包含解释器启动和探针 stdlib/参数解析开销；site_packages_imported 为 PySide6+shiboken 包导入，Qt 阶段为 QtWidgets 导入；readiness 包含应用导入/装配/窗口显示/一次 processEvents，不代表物理首帧。
首次未清 OS 页缓存，且前面已运行成功验证，因此叫“首次样本”而不是冷启动。各阶段中位数不能简单相加得到总时长中位数。

| 模式/阶段 | 首次 ms | 重复中位数 ms | 重复最小～最大 ms | 重复总体标准差 ms |
|---|---:|---:|---:|---:|
| packaged_total/total | 224.721 | 216.564 | 215.321–286.239 | 27.823 |
| source_phases/total | 241.525 | 209.373 | 204.588–231.489 | 9.608 |
| source_phases/interpreter_ready | 57.220 | 39.406 | 38.849–47.206 | 3.155 |
| source_phases/site_packages_imported | 65.274 | 66.691 | 64.689–71.466 | 2.422 |
| source_phases/qt_imported | 42.484 | 36.271 | 35.339–52.236 | 6.395 |
| source_phases/readiness | 41.940 | 38.543 | 38.319–40.652 | 0.873 |
| source_phases/cleanup | 0.287 | 0.307 | 0.300–0.327 | 0.009 |
| source_phases/process_exit | 34.319 | 26.657 | 26.070–28.014 | 0.675 |

**产物来源：** dist/Upper/build-info.json 记录 builder_commit=`a9b716436244a76657aaa2bf7debbd8633615007`、builder_dirty=true，Python3.13.5、linux-arm64。没有可关联的 CI run 字段，run 未验证；不能声明它来自 50fbd4c 或本轮 HEAD。源码分阶段测量时 HEAD 为 2059989，后续 aa8d13c 只添加 harness 和索引，应用源码没有再变。

| 文件 | SHA256 |
|---|---|
| dist/Upper/Upper | 97fa4a727cd546a978df603f5a478aa01aedb24592ae25d9c91ad684edf6c809 |
| dist/Upper/bundle/builder.dat | c8e53e2dcf286ac4fd7547551d78edaacaee4e1f4416b446669163eaf24f1c05 |
| dist/Upper/runtime/bin/python3.13 | c7ed98aeab6807ca0d2d20331202bd24184dcead6963e7a4d87d6c87c7e7b920 |
| dist/Upper/runtime/lib/libpython3.13.so.1.0 | 689a55b9952ab7a032270c6edf4be5e1a51e3e9d50b061663a9498c1cfefd201 |
| dist/Upper/site-packages/PySide6/QtWidgets.abi3.so | 242d2dc900b48a628dd9f6fe1c63dc628ce796a006e5fe13bcb190320b882da5 |
| dist/Upper/site-packages/PySide6/Qt/lib/libQt6Gui.so.6 | 6722d78273d4a2c0c78263062c0297ab939968d321f97013d2dc2ef4d1fd7a63 |
| dist/Upper/build-info.json | 1bcf8132d5f067de17e7a3db334b06d0df5c275a027d3603274d9da739aef730 |
| .tmp/builder-rename/archive/build/optimization-check/system-libs/extracted/usr/lib/aarch64-linux-gnu/libEGL.so.1.1.0 | 40c8eb369e48dd97017e504c6adf5e3ec7f9647c3f11625df4b55f73370ff3d9 |
| .tmp/builder-rename/archive/build/optimization-check/system-libs/extracted/usr/lib/aarch64-linux-gnu/libEGL.so.1 | 40c8eb369e48dd97017e504c6adf5e3ec7f9647c3f11625df4b55f73370ff3d9 |

**commit：** `aa8d13c`。残留风险：offscreen 非真实桌面；现有产物来自 dirty 树，和当前 HEAD 同一性不可证。本次拿到了成功 readiness，但没有宣称性能优化前后加速，没有重建发行包冒充同版本对比。

## 最终汇总与回归

| 项目 | 状态 | 验证结果 |
|---|---|---|
| ① 诊断脱敏 | 已完成 | 新增 5 项，无网络；2 次请求/1 次等待及最终异常不变 |
| ② 注解与 E9,F | 已完成 | 0 lint 问题；F821 注入 rc=1；类型反射成功 |
| ③ 测试/覆盖 | 已完成 | 新增 18 项；行覆盖 71.09%→71.84%，分支 58.43%→59.99%（同口径） |
| ④ 文档 | 已完成 | 收集规则修正；策略正文去重；本地命令和环境边界已写 |
| ⑤ 启动 | 已完成 | 6 次成品成功、6 次源码阶段成功；成品重复中位数 216.564 ms |
| 全量 pytest | 通过 | 555 passed / 6 skipped in 17.09s，rc=0；原基线 532/6，新增 23 项 |
| check_comments | 通过 | 153 个项目文件，0 问题 |
| 远端 CI / 旧 Python 真机 / 物理首帧 | 未验证 | 无 push；没有对应真机；offscreen 不代表真实首帧 |

最终命令：
```bash
PYTHONDONTWRITEBYTECODE=1 .tmp/ci-audit/venv/bin/python -m pytest -q -rs -p no:cacheprovider --basetemp=.tmp/optimization-audit/final-tmp --durations=15 --junitxml=.tmp/optimization-audit/final-junit.xml
PYTHONDONTWRITEBYTECODE=1 python tools/check_comments.py
```
final-tests.log、final-junit.xml、final-comments.log 为原文；6 skip 与基线相同：缺 PySide6、2 个 Windows 特有、2 个 E2E opt-in、缺 native 工具组合。原有 C/Cython 真实编译用例仍执行，没有移除或 mock 掉。

## Git 收尾

`git log --oneline -n 8`：
```
aa8d13c perf: add reproducible rootless startup and provenance measurements
2059989 docs: align test discovery and explain lint coverage and GUI prerequisites
6e9396a test: cover input drift and offline toolchains with subprocess coverage
fecd314 fix: resolve EggConfig annotation and gate E9 F lint once in CI
92b9073 fix: redact credentials in build and network diagnostics
50fbd4c ci: remove serial loopback probe deadline without changing assertions
9eca356 ci: remove implicit pip transfer limits and finalize coverage docs
0c31ecf fix: recognize Windows directory collisions when publishing rebuilt caches
```
`git status --porcelain`：
```
```
输出为空。共 5 个本地 commit，没有 push、tag、remote 修改，没有改动 deva。
报告：`/home/agent/shared_workspace/pc/py_upper/.tmp/optimization-audit/EXECUTION-REPORT.md`。
