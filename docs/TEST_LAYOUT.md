# 测试与 CI

本仓库维护的自动化测试统一放在根 `tests/` 下，运行时显式指定该目录：`python -m pytest tests -q`。不保留根 `pytest.ini` 或根 `conftest.py`，不自定义测试收集钩子。无参数运行 pytest 会使用其默认目录扫描，不作为项目约定入口。
应用测试位于 tests/app，基座测试位于 tests/tools，构建器与原生启动器的集成回归集中在 tests/tools/builder，涵盖启动器部署、缓存租约、内存导入器和标准库字节码。tests/conftest.py 提供路径，tests/app/qt_fakes.py 提供 fake Qt，tests/tools/conftest.py 为每个构建测试建立独立 BuildContext；fake 不能替代真实 Qt。

## 本地命令

使用安装了 pytest、setuptools、wheel、Cython、PyYAML 的开发解释器；coverage 和 Ruff 是额外质量工具。虚拟环境及临时产物放仓库外，不创建仓库内 .tmp。

```bash
python -m pytest tests -q
python -m pytest tests/app -q
python -m pytest tests/tools -q
python tools/check_app_tests.py
python tools/check_comments.py
ruff check --isolated --select E9,F app/src tools tests
BUILDER_E2E=1 python -m pytest tests/tools/test_e2e_local.py -q
```

E2E 使用运行 pytest 的解释器执行构建工具。目标默认用同一个解释器，要求本机 CPython 3.11+，具备 pip、开发头文件与共享库。Python 3.10 宿主需显式选择目标，例如在 POSIX 环境运行以下命令。

```bash
BUILDER_E2E=1 BUILDER_E2E_PYTHON="$(command -v python3.11)" python3.10 -m pytest tests/tools/test_e2e_local.py -q
```

Windows PowerShell 使用 `$env:BUILDER_E2E="1"`，需要分开指定时将 `$env:BUILDER_E2E_PYTHON` 设为目标 python.exe 的路径。E2E 需要本机编译器及目标工具，Linux 原生重定位测试另需 patchelf。Windows 专属测试在其他平台跳过，Qt 未安装时 GUI 用例跳过。
独立应用门禁只复制 app 与 tests/app，不携带 tools/launcher；禁止用缺基座 skip 掩盖耦合。布局回归检查 Git 未忽略的项目测试（含未跟踪新增文件）是否全部位于 `tests/`，并核对实际收集集合及重复 node id；Git 只用于布局校验，不参与 pytest 收集。

覆盖采集前必须将 COVERAGE_FILE 设置为仓库外的绝对文件路径，不依赖仓库配置文件。然后执行：

```bash
python -m coverage run --branch --source=app/src,tools -m pytest tests -q
python -m coverage report
```

覆盖只统计实际运行的 Python；隔离解释器、C++/Cython 成品及独立入口不保证自动纳入。行覆盖和分支覆盖分别报告，不把混合百分比叫行覆盖。

## CI 契约

[validate.yml](../.github/workflows/validate.yml) 对 push、PR、手动与定时触发执行完整链路，不设分支、tag、路径过滤。
scope 固定宿主 3.10、3.11、3.12、3.13，从应用模板读取打包目标版本。3.10 宿主额外运行以 3.11 为目标的完整本地 E2E。Actions 固定 commit SHA。上游预发布探索独立于交付门禁。
宿主矩阵按 tools/requirements.txt 缓存 pip 下载。原生矩阵仅保存 PBS 归档、python.org ZIP 和构建器 pip 缓存。缓存键包含目标、runtime 版本及应用配置摘要，配置变更时可复用同目标同版本的下载输入。
scope 执行 Ruff 0.17.6 的 E9,F 门禁；不覆盖 E402、全量风格规则或静态类型检查。当前没有 mypy/pyright 门禁。
CI 应用依赖限于 Qt 与可选 qasync，不预装串口、BLE 等业务库；Windows x86 无 Qt wheel，只验证无第三方依赖的工具链与模板打包。
版本腿通过 tools/test.py 的 60 秒进程硬超时执行全量测试、注释检查和独立应用副本；原生矩阵按 tests/app、tests/tools/builder、其余 tests/tools 分三个测试进程，每个进程仍限制 60 秒并保留日志，随后执行 E2E、doctor、构建与所选 GUI smoke。Linux ARM64 生成 TGZ/DEB 并解包验证；七目标清单汇总后由 CI / required 阻断失败。
没有项目 concurrency group/max-parallel，fail-fast=false；实际并发由平台容量决定。定时触发从默认分支读取工作流。
GUI offscreen、mock 签名与安装包生成不替代真实桌面、正式证书、公证、安装升级卸载验收。
