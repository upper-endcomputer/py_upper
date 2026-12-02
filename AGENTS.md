# py_upper Project Agent Guide

本文件是 **py_upper 的项目级长期记忆**，给所有在本仓库工作的 coding agent 读。
它只记录“动手前必须知道”的规则和入口；细节以 `README.md` 与
`docs/DEVELOPMENT_GUIDE.md` 为准，不在这里复制第二份。

## 这个仓库是什么

- 跨平台 Python 应用运行时与打包流水线：TargetSpec → Runtime/SDK → wheels →
  Cython → native closure → 静态校验 → import smoke → launcher smoke。
- 唯一公共构建入口：`tools/build.py`；构建实现：`tools/builder/`。
- 应用源码：`app/src/`；应用配置模板：`app/pyproject.toml.example`。
- 本地配置 `app/pyproject.toml` **不入库**；克隆后先复制模板。
- `runtimes/`、`build/`、`dist/`、`.cache/` 都是生成物，不入库，也不要手工维护。

## 常用命令

```bash
# 首次克隆
cp app/pyproject.toml.example app/pyproject.toml

# 环境/目标/工具链
python tools/build.py --doctor

# 构建 / 构建并运行 / 只校验
python tools/build.py
python tools/build.py --run
python tools/build.py --verify

# 测试
python -m pytest tests -q
BUILDER_E2E=1 python -m pytest tests -q

# 构建失败时看完整 traceback
BUILDER_TRACEBACK=1 python tools/build.py
```

## 不可破坏的约束

- `app/src/` 是空白应用模板，不预置具体业务、演示服务或业务模型；不要再套一层项目包名。
- 应用模块默认 Cython 化；`__init__.py` 保留为 package marker；第三方依赖不 Cython 化。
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
- 不要用静默 fallback 或吞异常来“修好”构建；让失败可见。
- 不新增独立版本史、一次性审计报告或本机测试成绩；验证证据写入对应提交和 CI。
- 提交说明使用中文。首行单独写 `<background>:`，下一行概括本次变更；随后按顺序单列 `<fix>:`、`根因:`、`验证:`、`影响:`。验证只记录与该提交对应的检查和结果。
- 应用及 CI 依赖只保留模板需要的 Qt、可选异步生命周期和源码解析支持；不预置串口、BLE 等业务依赖。
- 不要提交 `app/pyproject.toml`、`runtimes/`、`build/`、`dist/`、`.cache/`。
