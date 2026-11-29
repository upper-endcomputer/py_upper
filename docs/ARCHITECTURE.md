# builder 架构与应用边界

| 目录 / 入口 | 职责 |
| --- | --- |
| [app](../app) | 可独立替换的应用：配置、src 与资源；不导入 builder |
| [tools/build.py](../tools/build.py) | 选择应用、解析 CLI、编排构建与发布 |
| [tools/builder](../tools/builder) | Target、runtime/SDK、wheel、Cython、native 闭包、裁剪、验证和发布 |
| [launcher](../launcher) | C++ 启动器定位 bundle、加载 CPython、注册合并模块、执行入口 |
| [tests/app](../tests/app) | 应用契约及 fake Qt 测试 |
| [tests/tools](../tests/tools) | 构建器及 launcher 回归 |

构建顺序：runtime/SDK → wheel 与应用编译 → launcher → 候选包与原生闭包/裁剪 → 静态验证与可执行目标 smoke → 发布。候选包验证成功后才替换旧成品；跨文件系统发布不能保证断电原子性。
构建中间目录统一由 BUILDER_BUILD_ROOT 决定，dist 仍属于构建仓库。缓存、工作区锁与输入锁不是同一机制。

## 应用契约

应用目录包含 pyproject.toml 和 src；资源可放 resources。入口由 tool.builder.entry 指定，相对 src，导出返回退出码的 main()。源码入口装配在 [application.py](../app/src/application.py)。
工具只读取 tool.builder；旧 tool.appbuild 表被当作普通未知表忽略，旧 APPBUILD 变量无兼容回退。迁移时同步修改本机配置、CI 和启动环境并重建，不混装旧 launcher 与新归档。

launcher 导出 BUILDER_HOME、BUILDER_APP_NAME 等运行时信息；应用通过 [utils/paths.py](../app/src/utils/paths.py) 定位资源和名称。源码名称解析仅支持简单单行引号字符串，不是完整 TOML 解析器。
Qt 名字统一经 [qt_compat.py](../app/src/utils/qt_compat.py) 代理，不要求应用依赖构建器。MVVM 是示例结构，不是打包约束。

## 状态与生命周期

Model 保存可观察状态，ViewModel 暴露属性与命令，View 管理订阅和窗口；ServiceLocator 负责查找，application 负责对象图装配。共享 ViewModel 由容器统一清理，View 不重复销毁它。
同步退出由应用适配器清理；异步入口额外管理任务取消与服务逆序关闭，见 [发布与异步生命周期](RELEASE_AND_ASYNC.md)。硬件协议和真实桌面交互需要业务自身验证。
