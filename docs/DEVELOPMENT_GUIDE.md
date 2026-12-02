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

源码运行需要先给所选解释器安装应用依赖。模板不替用户声明依赖；本机配置中的依赖和目标 runtime 需自行选择。

```bash
python -m pip install PySide6 "tomli; python_version < '3.11'"
python app/src/main.py
python tools/build.py --doctor
```

模板是一个空白主窗口；需要异步生命周期时按需声明 qasync。源码模式应用名读取本机配置，缺失时回退模板；构建仍要求本机配置。源码解释器早于 Python 3.11 时需安装 tomli，模板的 source extra 记录这一开发依赖；打包应用从 launcher 读取名称，不因此引入 TOML 运行时依赖。
同一工作区构建受锁保护；多工作区默认共享构建根，也会互斥。并行工作请分别指定 `BUILDER_BUILD_ROOT`。
构建器在首次使用空构建根时写入目录标记。clean 校验标记后删除该根并保留 dist。升级前的非空缓存仍可用于构建；需要重置时可先将旧缓存移开，下一次构建会初始化新根。交互运行在发布完成并释放构建锁后启动。不要删运行中的缓存或手改生成的 C 文件。

## 排错

| 症状 | 检查与处理 |
| --- | --- |
| Qt 平台插件缺失 | 检查 qt_platforms 白名单、目标平台插件及其动态库；qt=all 可辅助定位裁剪问题 |
| Qt5 事件循环接口不匹配 | 使用 utils.qt_compat.exec_loop，不直接绑定 Qt6 exec |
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

[启动探针](benchmarks/startup.py) 使用当前配置对应的 dist 产物与应用源码，分别记录打包进程总时长和源码 readiness 阶段；要求该产物实际存在。输出目录必须放仓库外。默认从产物 build-info.json 解析目标 Python，支持 macOS .app、Windows 和 Linux 布局；仅运行宿主目标。可用 --bundle/--app 指定产物及源码，--executable 指定重命名的 launcher；--library-dir 仅在需要额外系统库时提供：

```bash
python docs/benchmarks/startup.py --output /tmp/py-upper-startup --runs 6
python docs/benchmarks/startup.py --help
python tools/desktop_probe.py --help
```

真实桌面探针需指定 xcb、wayland、windows 或 cocoa 和输出目录，不回退 offscreen。readiness、窗口 exposed 与物理首帧不是同一指标；失败退出时间不能当启动性能。正式签名、公证和系统安装升级需在对应环境验收。
