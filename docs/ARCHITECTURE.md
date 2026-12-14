# builder 架构与应用边界

| 目录 / 入口 | 职责 |
| --- | --- |
| [app](../app) | 可独立替换的应用：配置、src 与资源；不导入 builder |
| [tools/build.py](../tools/build.py) | 解析 CLI、选择应用、管理工作区锁，解锁后交互启动 |
| [pipeline.py](../tools/builder/pipeline.py) | 准备构建输入、编排候选包验证、签名与发布 |
| [tools/builder](../tools/builder) | Target、runtime/SDK、wheel、Cython、native 闭包、裁剪、验证和发布 |
| [launcher](../launcher) | C++ 启动器定位 bundle、加载 CPython、注册合并模块、执行入口 |
| [tests/app](../tests/app) | 应用契约及 fake Qt 测试 |
| [tests/tools](../tests/tools) | 构建器及 launcher 回归 |

构建顺序：runtime/SDK → wheel 与应用编译 → launcher → 候选包与原生闭包/裁剪 → 静态验证与可执行目标 smoke → 发布。候选包验证成功后才替换旧成品；跨文件系统发布不能保证断电原子性。
构建中间目录统一由 BUILDER_BUILD_ROOT 决定，dist 仍属于构建仓库。缓存、工作区锁与输入锁各自独立。构建器通过 [fs.publish_paths](../tools/builder/fs.py) 替换已验证的 wheel 目录、安装树和交付物，每次替换失败时恢复对应的旧内容。

## 应用契约

应用目录包含 pyproject.toml 和 src；资源可放 resources。入口由 tool.builder.entry 指定，相对 src，导出返回退出码的 main()。源码入口装配在 [application.py](../app/src/application.py)。
构建配置只接受 [tool.builder] 表，缺失或类型错误时明确失败；环境变量使用 BUILDER_*。默认应用目录固定为 app/，其他位置通过 --app 或 BUILDER_APP_DIR 显式选择，不探测仓库根配置。

launcher 导出 BUILDER_HOME、BUILDER_APP_NAME 等运行时信息，应用通过 [utils/paths.py](../app/src/utils/paths.py) 定位资源和名称。源码和构建器在 Python 3.10 下使用 tomli，在 3.11+ 下使用标准库 tomllib。两者都支持 TOML 注释、转义和点键，无效配置直接报错。
Qt 名字统一经 [qt_compat.py](../app/src/utils/qt_compat.py) 按需加载 PySide6，不要求应用依赖构建器。MVVM 是模板提供的通用框架，构建器只依赖文件契约。

## 状态与生命周期

application 是唯一对象图装配入口：注册一个无预设状态的 BaseViewModel，创建一个空白 MainWindow，并直接注入配置名称。模板不预建业务模型、服务、命令或子窗口。

具体应用需要状态时扩展 BaseViewModel，使用 ObservableProperty 与命令绑定；绑定订阅 ViewModel 的属性名通知，首次绑定立即同步值，替换同名属性后继续更新，缺失属性、命令或控件接口明确报错；需要模型或服务时按实际职责创建并由 application 注入。容器只保存视图、ViewModel 和唯一运行状态。共享 ViewModel 由容器统一清理，View 不重复销毁它。
同步退出由应用适配器清理。异步入口额外管理任务取消与服务逆序关闭，见 [发布与异步生命周期](RELEASE_AND_ASYNC.md)。两条路径仅在清理失败时加载异常组，Python 3.10 使用 exceptiongroup，3.11 起使用内置类型。具体业务与真实桌面交互需要应用自身验证。

## 构建上下文与输入锁

CLI 完整解析后创建 BuildContext（应用路径、构建根、locked 模式），显式传入执行入口。
执行入口用 ContextVar 在本次同步流水线范围绑定上下文；阶段通过路径访问器读取，
不再导入 APP/BUILD/LOCK 等应用相关常量。首次读配置校验全部构建字段和 TOML 类型，拒绝未知字段，然后形成快照，异常和嵌套调用
退出后恢复上一个上下文。独立调用必须显式进入 `with use_context(BuildContext.create(...)):`，未绑定上下文（包括新线程）直接报错。编译工作线程只执行
已经构造好的命令，不负责选择应用。

输入锁位于应用根 builder.lock.json。锁定 wheel 校验只读取该锁，由 input_lock
实现；wheel manifest 仅记录解析结果和导入名。缺失、重复、错误摘要明确失败，
不回退 manifest。通过 --app <应用目录> --lock 生成该应用的输入锁。

Target 只描述平台与架构，wheel 平台基线通过参数显式传入；RuntimeSpec 固定版本、ABI 与平台标签，创建后不会随活动应用改变。依赖声明读取归 config，Mach-O 签名归 native/signing，编译与发行共用它们而不互相导入。测试扫描包含函数内导入的构建模块依赖图，禁止循环依赖。

容器拥有注册对象：重复名称或同对象别名均报错，不能覆盖旧对象绕过释放。关闭会尝试全部资源，并通过异常组保留所有失败。
