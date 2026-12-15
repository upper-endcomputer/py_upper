# builder 开发使用指南

安装与构建入口见 [README](../README.md)，完整配置以 [模板](../app/pyproject.toml.example) 和 [配置参考](CONFIGURATION_REFERENCE.md) 为准。以下命令从仓库根执行。

## 环境与日常开发

宿主 Python 执行构建工具，目标 Python 决定运行时 ABI 和 wheel；交叉构建还需要目标 SDK、编译器与 wheel，不能据目标列表推断任意组合均可用。

| 宿主 | 原生构建工具 |
| --- | --- |
| Linux | gcc/g++、cmake、ninja、binutils；库重定位需要 patchelf |
| macOS | Xcode Command Line Tools、cmake、ninja |
| Windows | Visual Studio C++ Build Tools、cmake |

无 VS 的 Windows 交叉目标可设置 `BUILDER_WINDOWS_TOOLCHAIN=zig`；Zig 输入由构建器下载并校验。交叉产物不在宿主执行目标 smoke。
开发解释器优先级为 `BUILDER_PYTHON`、应用目录虚拟环境、当前解释器、PATH 中的 Python。缺少 Cython 时构建器在构建根的 host-tools 中准备工具。

源码开发和构建宿主支持 Python 3.10+。在所选解释器中安装开发和应用依赖。打包目标由 `[tool.builder.runtime].python` 独立指定，最低为 Python 3.11。

```bash
python -m pip install -r tools/requirements.txt PySide6
python app/src/main.py
python tools/build.py --doctor
```

单独复制应用后，在 Python 3.10 下运行源码需要安装 `tomli` 和 `exceptiongroup`。构建器在 3.10 下通过 `backports.tarfile` 提供归档过滤，3.11+ 使用带 `tarfile.data_filter` 的标准库。模板提供空白主窗口，异步入口按需声明 qasync。源码模式从本机配置或模板读取应用名，构建需要本机配置。打包应用从 launcher 读取名称。
同一工作区构建受锁保护；多工作区默认共享构建根，也会互斥。并行工作请分别指定 `BUILDER_BUILD_ROOT`。
构建器在首次使用空构建根时写入目录标记。clean 校验标记后删除该根并保留 dist。升级前的非空缓存仍可用于构建；需要重置时可先将旧缓存移开，下一次构建会初始化新根。交互运行在发布完成并释放构建锁后启动。不要删运行中的缓存或手改生成的 C 文件。

## Git 协作

按 [Git 使用规范 V1.0](GIT_GUIDELINES.md) 选择工作分支。首次克隆后，在仓库根目录启用[提交模板](../.gitmessage)。

```bash
git config --local commit.template .gitmessage
git config --show-origin --get commit.template
```

提交前用 `git diff --cached` 核对文件和内容，运行[对应测试](TEST_LAYOUT.md)。`git commit` 打开模板，使用 `-m` 或 `-F` 时自行按规范填写。自测通过后推送工作分支，在 GitHub 发起 PR。合并后按目标分支和提交 SHA 核对集成验证结果。

## 排错

| 症状 | 检查与处理 |
| --- | --- |
| Qt 平台插件缺失 | 检查 qt_platforms 白名单、目标平台插件及其动态库；qt=all 可辅助定位裁剪问题 |
| PySide6 导入失败 | 检查缺失模块或原生库；应用不会自动切换到其他 Qt binding |
| Unresolved native dependencies | 检查原生依赖清单；可选组件用 native.exclude；必要系统库必须在目标机可用 |
| Linux 缺 libEGL/libGL/libxkbcommon | offscreen 仍需动态链接依赖；检查目标架构及系统运行库，不往 dist 混入异架构库 |
| No PBS runtime metadata | 检查精确版本与公开下载索引；构建不要求 GitHub token |
| 网络等待过久 | 显式设置 BUILDER_HTTP_TIMEOUT/BUILDER_HTTP_RETRIES；pip 使用 BUILDER_PIP_TIMEOUT/BUILDER_PIP_RETRIES |
| Windows 发布目录被占用 | 退出旧成品、使用成品解释器的编辑器或持有文件的进程后重试 |
| 双击无响应 | 设置 BUILDER_NO_DIALOG=1 获取退出码；查看 launcher 报错和临时目录中的 traceback 日志 |
| 改名或源码没有生效 | 确认读取的应用配置与入口；清理构建根后重建；旧名 dist 产物不会自动删除 |
| SDK 导库缺失 | 检查目标 SDK 是否完整，不能用发布 runtime 替代编译 SDK |

`BUILDER_TRACEBACK=1` 保留构建 traceback；发布日志前需自行检查绝对路径与应用异常内容。现有诊断脱敏不等于所有应用日志都经过脱敏。

## 测量

[启动探针](../tools/startup_probe.py) 使用当前配置对应的 dist 产物与应用源码，分别记录打包进程总时长和源码 readiness 阶段；要求该产物实际存在。输出目录必须放仓库外。默认从产物 build-info.json 解析目标 Python，支持 macOS .app、Windows 和 Linux 布局；仅运行宿主目标。可用 --bundle/--app 指定产物及源码，--executable 指定重命名的 launcher；--library-dir 仅在需要额外系统库时提供：

```bash
python tools/startup_probe.py --output /tmp/py-upper-startup --runs 6
python tools/startup_probe.py --help
python tools/desktop_probe.py --help
```

真实桌面探针需指定 xcb、wayland、windows 或 cocoa 和输出目录，不回退 offscreen。readiness、窗口 exposed 与物理首帧不是同一指标；失败退出时间不能当启动性能。正式签名、公证和系统安装升级需在对应环境验收。

## 输入锁与隔离工作目录

`--lock` 在目标原生环境生成应用锁。`--locked` 按锁定的 runtime/SDK URL 和 SHA256 获取输入，按精确 wheel 版本及哈希恢复依赖，不重新解析依赖 marker。跨目标构建有依赖时必须提供目标原生锁。local runtime 提供方仍要求操作者提供声明的本地 runtime/SDK。

首次写锁只允许锁文件不存在。已有锁无法读取、JSON 或目标表结构损坏、格式或项目与运行时契约不匹配时，构建器报错并保留原件。先修复权限或从备份恢复。确认需要切换项目、目标 Python 或提供方时，先移开旧锁，再在各原生目标重新生成。

工作状态位于 `<构建根>/apps/<应用路径摘要>/<Python版本>/`，其下 staging、wheels、native 与发布候选目录按 target 隔离。下载缓存共享，`--clean` 仍校验所有权并清理整个构建根。

CLI 动作仅使用 `--doctor`、`--run`、`--verify`、`--lock`、`--release`、`--clean`；无动作选项表示构建，不支持位置命令。
