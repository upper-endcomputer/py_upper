# 当前提交的 Python 兼容验证与远端 CI 现状

本地 Python 3.8–3.13 已逐版实跑通过；当前 HEAD 的远端 CI 未验证（未推送），不能宣称本轮远端全绿。
目标 HEAD：`aa8d13c4ac5e3aa1f4b9fa29b0401a8de1dd27c6`，develop。原有五项优化提交保持不变。
本轮确认继续禁止 push；没有 push、tag、改 remote、安装 root 包、修改业务文件或依赖 pin。

## 远端核对：仅现状

```bash
git ls-remote origin develop
git rev-list --left-right --count origin/develop...HEAD
```
输出：
```
50fbd4c195a014623011371f4e748e2cb28796c3	refs/heads/develop
0	5
```
没有 fetch。远端实时 SHA 与已有 origin/develop 记录相符，本地独有 5 个提交，远端独有 0 个。

只读请求（本次通过 Python urllib.request 执行等价 GET，无 gh、无凭据输出）：
```
GET https://api.github.com/repos/upper-endcomputer/py_upper/actions/runs?branch=develop&per_page=5
GET https://api.github.com/repos/upper-endcomputer/py_upper/actions/runs?head_sha=aa8d13c4ac5e3aa1f4b9fa29b0401a8de1dd27c6&per_page=100
GET https://api.github.com/repos/upper-endcomputer/py_upper/actions/runs/46237981717/jobs?per_page=100
```
当前 HEAD run 总数：**0**（current-runs.json）。最近成功 run [46237981717](https://github.com/upper-endcomputer/py_upper/actions/runs/46237981717) 对应旧提交 50fbd4c，有 21 个 success job（latest-jobs.json）。这不是本轮五项改动的验证证据。

| 最近 run | head_sha | 状态 | 结论 |
|---|---|---|---|
| 46237981717 | 50fbd4c195a014623011371f4e748e2cb28796c3 | completed | success |
| 46237558709 | 9eca356a5a8ab4dbd85772c53def01e4762fb3d8 | completed | success |
| 46237077394 | 0c31ecfdfb9a0d2e6c73cc9413bb95801f56f843 | completed | success |
| 46236844414 | 1d23cffb79d9bfce54412b36dbba3038aa2a3dc9 | completed | failure |
| 46236704162 | bf9c2d160e8fcb0774729bd5520b519818dd5464 | completed | failure |

## 本地逐版本实跑

环境：Linux ARM64；解释器通过临时目录内的 uv 获取 Python standalone，虚拟环境也在 `.tmp/optimization-audit/compat/`。
没有复用旧版本测试结果；每版重新安装可兼容的 pytest/setuptools/wheel/Cython/PyYAML/importlib-metadata，再运行全部测试、独立应用门禁和注释检查。
依赖解析由每个解释器版本决定；完整环境与版本见各目录 environment.json / version.log / install.log。

| 解释器 | 全量测试真实摘要 | 独立应用 | 注释检查 |
|---|---|---|---|
| Python 3.8.18 (default, Feb 25 2024, 03:35:41)  | 555 passed, 6 skipped in 21.80s | app-only: passed=61, skipped=1, errors=0, failures=0, forbidden_skip=False | 检查 153 个项目文件，发现 0 个问题 |
| Python 3.8.20 (default, Oct  2 2024, 15:14:40)  | 555 passed, 6 skipped in 23.21s | app-only: passed=61, skipped=1, errors=0, failures=0, forbidden_skip=False | 检查 153 个项目文件，发现 0 个问题 |
| Python 3.9.25 (main, Oct 31 2025, 22:59:33)  | 555 passed, 6 skipped in 20.08s | app-only: passed=61, skipped=1, errors=0, failures=0, forbidden_skip=False | 检查 153 个项目文件，发现 0 个问题 |
| Python 3.10.22 (main, Oct  9 2026, 15:20:35) [Clang 22.1.3 ] | 555 passed, 6 skipped in 20.40s | app-only: passed=61, skipped=1, errors=0, failures=0, forbidden_skip=False | 检查 153 个项目文件，发现 0 个问题 |
| Python 3.11.18 (main, Nov 24 2026, 16:56:16) [Clang 23.1.3 ] | 555 passed, 6 skipped in 19.53s | app-only: passed=61, skipped=1, errors=0, failures=0, forbidden_skip=False | 检查 153 个项目文件，发现 0 个问题 |
| Python 3.12.16 (main, Nov 24 2026, 16:57:15) [Clang 23.1.3 ] | 555 passed, 6 skipped in 20.59s | app-only: passed=61, skipped=1, errors=0, failures=0, forbidden_skip=False | 检查 153 个项目文件，发现 0 个问题 |
| Python 3.13.18 (main, Nov 24 2026, 16:57:09) [Clang 23.1.3 ] | 555 passed, 6 skipped in 20.60s | app-only: passed=61, skipped=1, errors=0, failures=0, forbidden_skip=False | 检查 153 个项目文件，发现 0 个问题 |

全部版本 555 passed / 6 skipped，无失败。每版独立应用 61 passed / 1 skipped；注释检查 153 个文件、0 问题。
相同的 6 skip：缺 PySide6；两个 Windows 平台限定；两个 E2E 需 BUILDER_E2E=1；native deployment 缺 cc/patchelf/readelf 组合。真实 Cython 依赖生成、C++ launcher/cache 探针仍执行，未用 mock 替换。
未安装 GUI binding，因此不能把本地全量测试叫作 GUI 全平台验收。

可复现脚本：
```bash
python -B .tmp/optimization-audit/compat/run_matrix.py
python -B .tmp/optimization-audit/compat/run_exact38.py
```
每版实际 argv、rc、外层墙钟分别保存在 local-results.json / exact38-results.json；表中秒数来自 pytest 本身，不混用安装或启动时间。
命令范式（版本替换为对应目录）：
```bash
PYTHONDONTWRITEBYTECODE=1 .tmp/optimization-audit/compat/3.8.18/venv/bin/python -m pytest -q -rs -p no:cacheprovider --basetemp=.tmp/optimization-audit/compat/3.8.18/tmp --junitxml=.tmp/optimization-audit/compat/3.8.18/junit.xml
PYTHONDONTWRITEBYTECODE=1 .tmp/optimization-audit/compat/3.8.18/venv/bin/python tools/check_app_tests.py
PYTHONDONTWRITEBYTECODE=1 .tmp/optimization-audit/compat/3.8.18/venv/bin/python tools/check_comments.py
```
完整脚本还固定 TMPDIR、UV_CACHE_DIR、PIP_CACHE_DIR、XDG_CACHE_HOME 到仓库内 .tmp，QT_QPA_PLATFORM=offscreen。

## 与远端全矩阵的区别和未验证项

本轮读取 actions/python-versions 官方安装清单（versions.json），按当前 workflow 的 Ubuntu22.04/x64 条件解析矩阵（matrix.json）：
3.16.0-alpha.2, 3.15.2, 3.14.10, 3.13.18, 3.12.16, 3.11.18, 3.10.22, 3.9.25, 3.8.18, 3.7.17.

- 本地 3.8.20 为最初 minor 解析版本，随后额外取得并实跑 CI 的精确 3.8.18；3.9–3.13 对应上述精确补丁版本，但宿主为 ARM64，远端兼容 job 为 x64。
- **3.7.17 当前 HEAD 未验证**：uv 的 Linux ARM64 发行源不可用，命令 `uv python install --no-bin --install-dir .tmp/optimization-audit/compat/pythons 3.8.18 3.7.17` 返回 `No download found for request: cpython-3.7.17-linux-aarch64-gnu`，rc=2，见 exact-old-install.log。随后单独下载 3.8.18 成功。未把 3.8 通过推断为 3.7 通过。
- 3.14–3.16 属当前 CI 更新版本矩阵，本轮旧 Python 3.8–3.13 本地任务未覆盖；此前 3.14 环境的单次测试也不替代当前完整远端矩阵。
- Windows 3.8.10、Windows x86/x64/ARM64、macOS x64/ARM64、Linux x64/ARM64 原生产物、发行包、远端 lint/required：**当前 HEAD 远端未验证（未推送）**。旧 run 成功仅说明旧提交现状。
- 没有触发旧 ref 的 workflow_dispatch 来冒充当前提交的验证。缺口是推送授权；本轮明确维持禁止，不重复请求。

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
输出为空。没有新 commit，没有 push，没有 tag，remote 仍为 git@github.com:upper-endcomputer/py_upper.git；未修改 deva 或 pc/ai_upper。

结论：本地旧 Python 3.8–3.13 验证完成，当前提交远端 CI 保持未验证，整个“当前提交远端全矩阵通过”目标尚未完成。
