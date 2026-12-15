# py_upper Project Agent Guide

本文件是 **py_upper 的项目级长期记忆**，给所有在本仓库工作的 coding agent 读。
它只记录“动手前必须知道”的规则和入口；细节以 `README.md` 与
`docs/DEVELOPMENT_GUIDE.md` 为准，不在这里复制第二份。

## 这个仓库是什么

- 跨平台 Python 应用运行时与打包流水线：Target / RuntimeSpec → Runtime/SDK → wheels →
  Cython → native closure → 静态校验 → import smoke → launcher smoke。
- 唯一公共构建入口：`tools/build.py`；构建实现：`tools/builder/`。
- 应用源码：`app/src/`；应用配置模板：`app/pyproject.toml.example`。
- 源码开发和构建宿主最低 Python 3.10，打包目标最低 Python 3.11。模板只使用 PySide6，egg 默认 extract。
- CLI 只接受动作选项（如 `--run`），无动作表示构建，不保留位置命令别名。
- 应用装配入口：`app/src/application.py`；原生启动器入口：`launcher/src/launcher.h`
  的 `launcher::run`。应用可以独立复制运行，不导入 `tools` 或 `builder`。
- 本地配置 `app/pyproject.toml` **不入库**；克隆后先复制模板。
- `runtimes/`、`build/`、`dist/`、`.cache/` 都是生成物，不入库，也不要手工维护。

## 常用命令

```bash
# 首次克隆
python -m pip install -r tools/requirements.txt
cp app/pyproject.toml.example app/pyproject.toml

# 环境/目标/工具链
python tools/build.py --doctor

# 构建 / 构建并运行 / 只校验
python tools/build.py
python tools/build.py --run
python tools/build.py --verify

# 测试
python -m pytest tests -q
python tools/check_app_tests.py
python tools/check_comments.py
ruff check --isolated --select E9,F app/src tools tests
BUILDER_E2E=1 python -m pytest tests/tools/test_e2e_local.py -q

# 构建失败时看完整 traceback
BUILDER_TRACEBACK=1 python tools/build.py
```

## 不可破坏的约束

- `app/src/` 是空白应用模板，不预置具体业务、演示服务或业务模型；不要再套一层项目包名。
- 应用模块默认 Cython 化；`__init__.py` 保留为 package marker；第三方依赖不 Cython 化。
- 应用生成物在复制入口过滤；第三方文件裁剪归 `trim` / Qt 裁剪策略。
  不按整个 `site-packages` 的扩展名删除或拒绝 C/C++、字节码等潜在运行时资源。
- 文件复制沿用 `tools/builder/fs.py` 的冲突与权限语义：覆盖符号链接时替换链接本身，
  不写入其指向内容；保留辅助程序执行能力，不照搬归档中的特权或限制性权限。
- Qt 只能通过 `app/src/utils/qt_compat.py` 引用；`app/src` 里不要直接写
  `.exec()` / `.exec_()`，用 `utils.qt_compat.exec_loop(app)`。
- App 名称的运行时真相是 `app/pyproject.toml` 的 `[tool.builder.app].name`；
  它会被编译进 launcher，改完必须重新构建。`app/pyproject.toml.example` 必须同步改，
  否则新克隆的人拿到的还是旧名。
- 版本号的运行时真相是 `[project].version`；测试从配置读取，不要硬编码版本；
  模板 `app/pyproject.toml.example` 同步维护。
- `dist/` 只接收验证后的候选包；同文件系统通过 rename 发布，跨文件系统复制
  不保证断电原子性。`--clean` 只清理构建根，保留 dist。
- `app/src/` 下的 `.dylib/.so/.dll/.pyd` 是正式输入，会进入 native dependency
  closure；不要当成临时文件删掉。
- `.vscode/settings.json` 的 `files.watcherExclude` / `search.exclude` 是构建稳定性
  的一部分，有测试锁住，不要删除。
- Windows / macOS / Linux 走不同的 Target 契约；不要假设宿主平台就是目标平台。
- MVVM 订阅共用 `mvvm/core/subscriptions.py`；每次登记有独立身份，退订必须幂等，
  旧句柄不能取消相同回调的其他登记。视图释放绑定，容器统一释放共享 ViewModel。

## 构建状态与缓存

- 应用路径、构建根和 locked 模式归 `BuildContext`；独立调用构建模块需进入
  `use_context`，不要新增依赖导入时环境的应用路径全局常量。
- 中间产物由 `BUILDER_BUILD_ROOT` 决定，工作树按应用路径摘要、Python 版本和 target 隔离。
  共享构建根必须互斥；并行工作区使用不同根。
  `--clean` 要求有效所有权标记，不通过删除标记或放宽目录校验绕过限制。
- 缓存命中必须覆盖影响结果的输入；固定 PBS release 改变时 runtime 与 SDK 都需失效。
  输入锁以应用根 `builder.lock.json` 为准，wheel manifest 不是备用锁。
  锁定构建恢复缺失的下载输入并校验摘要；跨目标依赖必须使用目标原生锁，不回退宿主解析。

## 改代码前先看哪里

- 配置、Qt 裁剪与 egg：`docs/CONFIGURATION_REFERENCE.md`
- 应用边界与 launcher：`docs/ARCHITECTURE.md`
- 验证与 CI：`docs/TEST_LAYOUT.md`
- 发布/签名/公证：`docs/RELEASE_AND_ASYNC.md`
- 环境、排错与测量：`docs/DEVELOPMENT_GUIDE.md`
- 变更历史：`git log`；文档只维护当前框架契约和可复用操作说明。

## 工作方式

- 改构建逻辑前，先读对应 guide 小节和现有测试；不要只看单个函数。
- 修 bug 先复现：`--doctor`、`--verify`、目标测试，必要时 `BUILDER_TRACEBACK=1`。
- 本仓库维护的自动化测试统一放在 `tests/`；运行时显式指定目录（`python -m pytest tests -q`），
  不使用根 pytest 配置或自定义收集钩子。
- 测试归属：`tests/app` 验证独立应用，`tests/tools` 验证构建器，
  `tests/tools/builder` 验证构建器与原生启动器交界。回归测试优先放入现有对应文件。
- 验证顺序：目标回归 → 全量测试及 lint/注释检查 → 受影响目标构建 → 最小运行 smoke。
  单元测试进程设置 60 秒硬超时；真实构建/E2E 单独执行。fake Qt、导入 smoke、
  offscreen 窗口和桌面首帧是不同证据，结论注明实际验证层级与平台。
- 不要用静默 fallback 或吞异常来“修好”构建；让失败可见。
- 不新增独立版本史、一次性审计报告或本机测试成绩；验证证据写入对应提交和 CI。
- 创建分支、提交、推送和发布前遵循 [Git 使用规范 V1.0](docs/GIT_GUIDELINES.md)。中文提交按 `.gitmessage` 写明背景和实际改动，一次只处理一个独立事项。日常推送工作分支，通过 PR 更新 `develop` 和 `main`。
- 应用及 CI 依赖只保留模板需要的 Qt、可选异步生命周期和源码解析支持；不预置串口、BLE 等业务依赖。
- 不要提交 `app/pyproject.toml`、`runtimes/`、`build/`、`dist/`、`.cache/`。
