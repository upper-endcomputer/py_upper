# py_upper 应用层解耦结果

本任务仅处理 /home/agent/shared_workspace/pc/py_upper 的 Widgets 模板。实际起点为 develop/08c2a99：b31db89 后增加了上一轮预审文档；origin 仍为 upper-endcomputer/py_upper，无 upstream。本轮不 push、不打 tag、不更换 remote、不修改依赖 pin、不安装 root 包。旧 APP_LAYER_PREFLIGHT.md 的 A/B 待选与阻塞结论已被本任务取代，保留原文仅作历史证据。

## 交付与边界

- 审计：APP_LAYER_AUDIT.md；原始逐行检索：APP_LAYER_DEPENDENCY_REFS.txt。
- 设计：APP_LAYER_DESIGN.md，先于代码提交；演练暴露的残留归属问题追加阶段 3。
- app 只拥有示例源码、资源、测试和应用配置。app/tests/conftest.py 只定位相邻 src，不导入 appbuild，也不受 APPBUILD_APP_DIR 改指外部应用影响。
- 基座测试迁到 tests/tools；两份混合回归文件中应用用例另拆回 app/tests，保留原函数、参数化和断言。根 pytest、CI、编辑器及活动维护索引更新。
- 原有 TOML 与 APPBUILD_* 是声明式窄接口，不是 app 对基座代码的反向 import。入口模块必须导出 main()；基座生成调用桥。未引入 shim、依赖或新的配置系统。
- 应用名称读取增加本应用 pyproject.toml.example 回退；本机 pyproject.toml 及 launcher 环境变量优先级不变。打包仍要求显式本机配置。源码文件数保持 24；没有改变窗口布局或删除示例功能。

## 文件和依赖计数

审计起点 131 个跟踪文件：app 55，app/src 24，app/tests 30，tools/appbuild 39，launcher 7。静态 import 边按 (来源文件, 导入模块) 去重：app → appbuild 原为 80 条、涉及 23 个文件，最终为 0 条。另列 12 条配置、环境、路径和发现逻辑边，不与静态 import 混算。

最终 app/src 24、app/tests 8、tests 26（含 conftest 与跨层集成回归）。24 个基座测试文件迁移，两份混合文件按函数拆分；文件增加不等于测试用例增加。

## 阶段门禁与提交

| 阶段 | 本地提交 | 完整 pytest | 启动 |
|---|---|---|---|
| 0 审计/设计 | e3fc904 | 508 passed, 4 skipped，19.80s | GUI OK offscreen |
| 1 测试所有权 | 21bb9db | 508 passed, 4 skipped，24.99s | GUI OK offscreen |
| 2 独立配置/入口验证 | 57d5052 | 511 passed, 4 skipped，17.47s | GUI OK offscreen |
| 3 混合用例与 fixture 隔离 | 55f777e | 511 passed, 4 skipped，17.30s | GUI OK offscreen |

新增三例逐条为：test_source_name_uses_owned_template_without_local_config（模板回退及本机覆盖）；test_application_runs_without_base_modules（仅复制应用源码执行，无 appbuild 导入）；test_selected_application_can_rename_entry_and_identity（独立入口、名称、identifier）。其余用例只是搬迁或改用独立 fixture，数量不变。

阶段 2 首跑为 1 failed / 510 passed / 4 skipped：新测试错误假定 entry_source 返回原始源码，实际为生成 main() 调用桥。修正新增测试及接口文档后才提交，未删旧断言。阶段 3 来自复刻反馈，不隐瞒阶段 1/2 当时尚有测试归属残留。

独立验证：`python -m pytest tests -q -rs` 为 449 passed, 4 skipped；`python -m pytest app/tests -q` 为 62 passed。4 个 skip 与基线一致：2 个 Windows 专属编译/句柄用例，2 个需要 APPBUILD_E2E=1 的完整打包 E2E。本任务没有把这些标成执行通过；源码真实 Qt offscreen 启动单独执行。

## 可复核命令与环境

未安装任何新包。复用仓库内 CPython 3.13.5、build/optimization-check/runtime-deps 和已解压系统库。所有新临时数据、pytest basetemp、归档缓存与 clone 均在 .tmp/app-decouple 下。验证入口：

```bash
bash .tmp/app-decouple/check.sh baseline-confirm
bash .tmp/app-decouple/check.sh stage1
bash .tmp/app-decouple/check.sh stage2-fixed
bash .tmp/app-decouple/check.sh stage3
```

脚本核心（完整脚本收录于 APP_LAYER_VERIFICATION.txt）：

```bash
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/build/optimization-check/runtime-deps"
export LD_LIBRARY_PATH="$PWD/build/optimization-check/system-libs/extracted/usr/lib/aarch64-linux-gnu"
export TMPDIR="$PWD/.tmp/app-decouple"
export APPBUILD_HEADLESS=1 QT_QPA_PLATFORM=offscreen APPBUILD_NO_DIALOG=1
runtimes/linux-arm64/3.13.5/bin/python3 -m pytest -q --basetemp=.tmp/app-decouple/stage3-tests
runtimes/linux-arm64/3.13.5/bin/python3 app/src/main.py
```

关键输出：`511 passed, 4 skipped`、`Hello from py_upper`、`GUI OK offscreen`。Qt offscreen 插件的 propagateSizeHints/raise 提示未导致失败；这验证真实控件装配和退出，不等于肉眼外观审查或全平台打包。

## 复刻合成演练

执行 `python .tmp/app-decouple/drills.py`；clone 使用 `git clone --no-hardlinks`，目录为 `.tmp/app-decouple/before-final` 和 `after-final`。原版起点 08c2a99，解耦版起点 55f777e。两边都只做同样 app 改动：

- project.name：py_upper → forked_product。
- 产品名/窗口标题：Upper → Forked Product。
- identifier：com.example.pyupper → org.example.forked。
- entry：main.py → product/start.py，移动原入口并增加 product/__init__.py。
- app 内生成本机 pyproject.toml，保留原有依赖 pin。

`git diff --name-only <起点> HEAD` 仅列 app/pyproject.toml.example、app/src/product/__init__.py、app/src/product/start.py（rename 检测）；本机配置仍忽略。基座没有为复刻做定制。

解耦前：507 passed, 4 skipped, 1 failed，失败是构建器测试硬断言模块 main 必须存在。GUI 和身份探针仍成功。解耦后：511 passed, 4 skipped，17.02s；GUI OK offscreen；身份输出 `Forked Product org.example.forked product.start`。修正后的基座测试用自建 fixture 测同样模块发现能力。

## 合并合成演练

不是实际 upstream 合并；没有 upstream remote，也没有声称真实上游冲突数。两侧共同从 08c2a99 派生 synthetic-base，分别合入产品分支：

```bash
git merge --no-commit --no-ff synthetic-base
git diff --name-only --diff-filter=U
# 对未合并文件统计行首 <<<<<<< 标记块
git merge --abort
git status --porcelain
```

第一组补丁只修改 tools/appbuild/appdir.py 与 launcher/src/PyUpper.cpp 注释，增加 docs/SYNTHETIC_BASE_UPDATE.md。前后均 0 冲突文件 / 0 冲突块。解耦后合并状态下 511 passed, 4 skipped，18.09s，GUI OK offscreen。

追加 `python .tmp/app-decouple/semantic_merge.py`：同一基座分支再增加真实行为变更，把 APPBUILD_APP_DIR 两侧空白去除，其余为上述 launcher 注释和文档；两侧使用同一补丁。用探针设置 `APPBUILD_APP_DIR="  app  "`，断言发现目录正确，并用真实 Qt 控件读取 windowTitle。

| 合成场景 | 解耦前冲突文件/块 | 解耦后冲突文件/块 | 解耦后合并状态验证 |
|---|---|---|---|
| 注释/文档基座补丁 | 0 / 0 | 0 / 0 | 511 passed, 4 skipped；GUI OK |
| 加入目录空白归一化行为 | 0 / 0 | 0 / 0 | 511 passed, 4 skipped，26.20s；GUI OK |

两侧真实窗口探针输出 `windowTitle= Forked Product` 和 `whitespace discovery OK`。旧基线在合并后仍是同一个 main 硬编码测试失败；这是旧基线应用定制耦合，不是文本合并冲突。不能从 0→0 声称降低冲突；本次证据证明特定基座更新与 app 定制能同时保留，以及改名后的基座回归不再错误依赖示例入口名称。

两个 clone 全部 merge --abort 成功，git status --porcelain 为空，无 MERGE_HEAD。主树始终未执行 merge，未产生合并提交。演练分支/提交只在临时 clone，产品名/包名改动未带回主树。

## 收尾与限制

六项请求已完成：审计、先行设计、三个实施阶段提交及门禁、仅 app 复刻、解耦前后合成合并对照、干净状态核验。原始命令与输出归档 APP_LAYER_VERIFICATION.txt，临时完整测试日志和演练脚本保留在 .tmp/app-decouple。

未执行事项属于验证边界：没有真实 upstream 合并，没有重新构建发布包或跑 Windows 专属用例，完整打包 E2E 保持仓库默认 skip；没有声称这些已验证。没有待用户决定或以“建议后续”替代的目标内未完成项。

最终收尾文档门禁：511 passed, 4 skipped，17.58s；GUI OK offscreen。提交后状态核验原始输出保存在 `.tmp/app-decouple/final-status.txt`。
