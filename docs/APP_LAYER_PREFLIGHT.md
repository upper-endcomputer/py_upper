迁移说明：本文中的标识与路径已按当前 builder 命名归一；历史命令原文以 423c357 提交版本为准，不把替换后的文本作为新的执行证据。当前实跑见 docs/TEST_LAYOUT_VERIFICATION.txt。

# 应用层解耦：仓库身份核验与阻塞报告

核验日期：2026-11-29。状态：触发用户安全阀，未进入代码迁移。

## 验收条件与执行边界

- [x] 只检查指定工作区，核对仓库根目录、分支、remote、提交与代码边界。
- [x] 保存当前文件清单、原始命令输出、实际耦合点和两种方案。
- [ ] 在正确的移植仓库逐文件标注上游原样 / 上游加自有补丁 / 纯自有，并重建 30 文件、82 块冲突证据。
- [ ] 先落盘可实施设计、接口、shim、迁移阶段与冲突文件对照。
- [ ] 分阶段迁移，逐阶段全量 1579 passed / 9 skipped / 0 failed 对齐、offscreen QML OK、本地提交；用例数变化逐条说明。
- [ ] 实施后执行指定 merge 演练、记录冲突并 abort。
- [x] 不 push、不打 tag、不建仓库、不换 remote、不修改依赖 pin、不安装 root 包。

## 实际仓库与预期不符

| 项目 | 任务预期 | 当前实测 |
|---|---|---|
| 根目录 | 当前有效目录中的 ai_upper 移植仓库 | `/home/agent/shared_workspace/pc/py_upper`，非另一个目录的软链接 |
| 分支 | develop | develop |
| HEAD | 含上游合并 482e0d02 | b31db89f6bb84adc3f0e3c0a683fd4861e39d421 |
| origin | ai_upper fork | git@github.com:upper-endcomputer/py_upper.git |
| upstream/develop | 存在，可演练 | remote 和 ref 均不存在 |
| 482e0d02 | 已合入 | `git rev-parse --verify` 退出 128 |
| 6676220d | 上游合并目标 | 本地对象存在：6676220d0c5b0f5d649e5fa75dcab168daa3be7c |
| QML 资源 | Deva 外壳、主题、Git 页 | 跟踪的 .qml / .qrc 文件为 0 |
| 启动验证标志 | QML OK | 源码实际输出 GUI OK，使用 Widgets 示例 |
| EGL 绕过目录 | .tmp/wm/usr/lib/aarch64-linux-gnu | 不存在 |

原始证据见 `APP_LAYER_PREFLIGHT_EVIDENCE.txt`。当前审计前 128 个跟踪文件与本地 origin/develop 全部一致；app/src 为 24 个文件，app/tests 为 30 个文件。相对历史对象 6676220d 按同路径 blob/mode 比较，3 个相同、68 个不同、57 个新增路径；这些数字不是 Deva 补丁归属或合并冲突数量。完整逐文件结果见 `APP_LAYER_PREFLIGHT_INVENTORY.md`。未联网刷新 remote，结论针对本地对象与工作区。

## 只读核对到的实际跨层依赖

1. imports 与组合根：`app/src/main.py` 导入 `application.main`；`application.py` 直接装配 AboutModel、GreetingService、MainViewModel、AboutWindow、MainWindow，并通过 MVVMQtApplication 管理生命周期。这是问候语/关于窗口示例，不是 Deva ChatViewModel 与 ShellBridge。
2. QML 注册：在 app 与 docs 中检索 `qml_shell|ShellBridge|QTextDocument|QML OK|Deva|deva` 没有命中；跟踪文件无 QML/qrc。不能为此补写一个 QML OK 字符串来冒充验收。
3. 配置：`application.py` 调用 `utils.paths.app_name()`，后者读取 `tool.builder.app`；实际 `app/pyproject.toml` 被忽略，模板 `app/pyproject.toml.example` 被跟踪。没有改动任何配置或依赖。
4. 打包：`tools/builder/appdir.py` 已通过 `--app` / `BUILDER_APP_DIR` 选择应用输入；`tools/builder/application_build.py` 处理编译；原生 `launcher/src/PyUpper.cpp` 承载归档与 CPython 启动。现有架构文档明确 app 是可替换示例输入，MVVM 不是打包器强制依赖。
5. 测试耦合：`tests/app/conftest.py` 从 builder.config 导入 APP，再将 APP/src 加到 sys.path；`test_app.py` 直接导入 application.run_application，并访问 utils.paths；`test_mvvm_example.py` 通过 fake Qt 验证示例对象图与控件。它们不是可证明保留聊天、多语言、主题或 Git 页的移植测试。

## 安全阀：两种方案与代价

### A：保持原需求，提供正确的 ai_upper 移植工作区

由协调方重新绑定包含 482e0d02、正确 origin/upstream、Deva 源码及基线报告的工作区，再从只读审计继续。当前代理不自行切换目录，不修改 remote，不借当前模板补建移植应用。

目标边界仍应是应用自有包（QML、正文渲染、多语言、主题、Git、业务 MVVM 及其测试）与模板基座；实际包名、公开启动/注册接口、shim 与文件级冲突对照必须等正确源码审计后决定。代价是重新绑定任务环境与重新核验基线，不增加功能迁移范围。这是符合原需求的方案。

### B：明确变更范围，处理当前模板的示例 app 与打包器边界

当前仓库已有 `app/` 输入与 `tools/builder/`、`launcher/` 的分离。可以针对示例装配、测试导入与打包接口继续审计，但那是模板工程任务；当前没有需要收拢的 Deva QML、正文渲染与 Git 页。代价是放弃本次原定的 Deva 行为保留与 1579/9 基线验收，需要另定验收条件。未获用户选择前不实施。

## 未执行项目及原因

- 完整三类归属、解耦设计和 30 个冲突文件对照：目标源码、merge 提交与 upstream ref 缺失，不能从模板历史猜造。
- 代码迁移、阶段提交、全量 pytest 和 QML 启动：尚未进入实施阶段；运行当前模板测试不能证明目标移植应用的行为。没有本轮 passed/skipped 数字，不引用既有文档结果冒充实测。
- merge 演练及 abort：没有 upstream/develop；未启动合并，因此没有 MERGE_HEAD 可 abort。冲突数不可测，不能报告 0 或宣称相对 30/82 降低。
- 当前只生成核验文档与证据；如提交，属于审计阻塞文档提交，不是通过阶段门禁的迁移提交。

待用户决定：A，由协调方把正确移植仓库绑定为本任务工作区；或 B，明确改为当前模板的示例应用/打包器边界任务。
