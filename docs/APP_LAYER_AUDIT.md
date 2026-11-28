# 应用层解耦只读审计

审计起点：08c2a99（b31db89 之后仅增加预审文档）。旧预审的 A/B 等待选择已作废。

计数口径：git ls-files 跟踪文件；import 边按 (来源文件, 被导入模块) 去重，动态字符串不算静态 import。
- app/: 55 文件
- app/src/: 24 文件
- app/tests/: 30 文件
- tools/appbuild/: 39 文件
- launcher/: 7 文件
- 全仓库：131 文件；app → appbuild 静态 import 边：80，涉及 23 个文件。

## app → base 静态边清单

| 来源 | 目标 |
|---|---|
| app/tests/conftest.py | appbuild.config |
| app/tests/test_app.py | appbuild.config |
| app/tests/test_audit_regressions.py | appbuild |
| app/tests/test_audit_regressions.py | appbuild.package |
| app/tests/test_audit_regressions.py | appbuild.runtime |
| app/tests/test_build_tool_compat.py | appbuild |
| app/tests/test_build_tool_compat.py | appbuild.application_build |
| app/tests/test_build_tool_compat.py | appbuild.compat |
| app/tests/test_build_tool_compat.py | appbuild.config |
| app/tests/test_build_tool_compat.py | appbuild.fs |
| app/tests/test_build_tool_compat.py | appbuild.input_lock |
| app/tests/test_build_tool_compat.py | appbuild.manifest |
| app/tests/test_build_tool_compat.py | appbuild.native |
| app/tests/test_build_tool_compat.py | appbuild.native.deps |
| app/tests/test_build_tool_compat.py | appbuild.native.inspect |
| app/tests/test_build_tool_compat.py | appbuild.package |
| app/tests/test_build_tool_compat.py | appbuild.runtime |
| app/tests/test_build_tool_compat.py | appbuild.toolchain |
| app/tests/test_build_tool_compat.py | appbuild.verify |
| app/tests/test_cli_lock_help.py | appbuild.fs |
| app/tests/test_config.py | appbuild |
| app/tests/test_config.py | appbuild.config |
| app/tests/test_config.py | appbuild.toolchain |
| app/tests/test_cython_dependencies.py | appbuild |
| app/tests/test_doctor.py | appbuild.config |
| app/tests/test_e2e_local.py | appbuild.compat |
| app/tests/test_e2e_local.py | appbuild.config |
| app/tests/test_e2e_local.py | appbuild.native.bundle |
| app/tests/test_e2e_local.py | appbuild.native.deps |
| app/tests/test_e2e_local.py | appbuild.native.inspect |
| app/tests/test_e2e_local.py | appbuild.toolchain |
| app/tests/test_egg.py | appbuild |
| app/tests/test_egg.py | appbuild.config |
| app/tests/test_egg.py | appbuild.egg |
| app/tests/test_egg.py | appbuild.egg_loader |
| app/tests/test_egg.py | appbuild.native.bundle |
| app/tests/test_egg.py | appbuild.package |
| app/tests/test_incremental_build.py | appbuild |
| app/tests/test_incremental_build.py | appbuild.config |
| app/tests/test_incremental_build.py | appbuild.toolchain |
| app/tests/test_manifest.py | appbuild.config |
| app/tests/test_manifest.py | appbuild.manifest |
| app/tests/test_merged_build.py | appbuild |
| app/tests/test_merged_build.py | appbuild.config |
| app/tests/test_merged_build.py | appbuild.egg |
| app/tests/test_merged_build.py | appbuild.egg_loader |
| app/tests/test_merged_build.py | appbuild.toolchain |
| app/tests/test_native_deployment.py | appbuild |
| app/tests/test_native_deployment.py | appbuild.config |
| app/tests/test_native_deployment.py | appbuild.egg_loader |
| app/tests/test_native_deployment.py | appbuild.native |
| app/tests/test_native_deployment.py | appbuild.native.inspect |
| app/tests/test_optimization_fixes.py | appbuild |
| app/tests/test_optimization_fixes.py | appbuild.config |
| app/tests/test_optimization_fixes.py | appbuild.fs |
| app/tests/test_optimization_fixes.py | appbuild.manifest |
| app/tests/test_package.py | appbuild.config |
| app/tests/test_package.py | appbuild.package |
| app/tests/test_pbs.py | appbuild |
| app/tests/test_pbs.py | appbuild.config |
| app/tests/test_pbs.py | appbuild.pbs |
| app/tests/test_qt_prune.py | appbuild |
| app/tests/test_qt_prune.py | appbuild.config |
| app/tests/test_qt_prune.py | appbuild.qt_prune |
| app/tests/test_release.py | appbuild |
| app/tests/test_release.py | appbuild.config |
| app/tests/test_startup_bytecode.py | appbuild |
| app/tests/test_startup_bytecode.py | appbuild.config |
| app/tests/test_trim.py | appbuild |
| app/tests/test_trim.py | appbuild.compat |
| app/tests/test_trim.py | appbuild.config |
| app/tests/test_trim.py | appbuild.trim |
| app/tests/test_verify.py | appbuild |
| app/tests/test_verify.py | appbuild.config |
| app/tests/test_verify.py | appbuild.egg |
| app/tests/test_verify.py | appbuild.native |
| app/tests/test_verify.py | appbuild.verify |
| app/tests/test_wheels.py | appbuild.config |
| app/tests/test_wheels.py | appbuild.toolchain |
| app/tests/test_wheels.py | appbuild.wheels |

## 非 import 边与 base → app

以下按来源组件和接口计逻辑边（不与逐模块 import 数混加），共 12 条：

1. app/src/utils/paths.py → app/pyproject.toml 的 tool.appbuild.app.name；只读取本应用数据，没有导入打包器。
2. app/src/utils/paths.py → launcher 导出的 APPBUILD_HOME / APPBUILD_APP_NAME（资源根、展示名）。
3. app/src/application.py → APPBUILD_HEADLESS 启动协议；输出 GUI OK。
4. app/tests/conftest.py → appbuild.config.APP/src（测试源码选择反向耦合）。
5. app/tests 的构建测试 → launcher、tools、CI、根文档/配置文件（Path parents[2]；详情见完整检索附件）。
6. tools/build.py → appdir.select_from_argv；--app 优先于 APPBUILD_APP_DIR，相对当前工作目录解析。
7. tools/appbuild/config.py → 默认 ROOT/app；存在 pyproject 或 example 时选中，否则识别根 pyproject 中 tool.appbuild；最终仍回退 ROOT/app。
8. config/application_build → APP/src、入口 main.py 默认或 tool.appbuild.entry，编译模块，无需导入应用。
9. package → APP/resources、应用依赖和配置，生成 launcher 编译常量及嵌入入口。
10. launcher/src/PyUpper.cpp → 嵌入入口 exec 或 runpy.run_path；CPython/归档加载只依赖协议，不认识 application/MVVM。
11. pytest.ini / .vscode/settings.json / .github/workflows/validate.yml → app/tests；CI 同时复制 app/pyproject.toml.example、生成运行时配置、缓存配置 hash。
12. README、docs → app/src、app/resources、app/tests 约定；基座文档可描述输入契约，但不拥有应用实现。

test_app.py 的 import application.run_application 属于 app 内部边，不是 app → base；其中导入 appbuild.config 的一致性断言才是跨层集成测试。

## 判断

现有打包和 launcher 边界已足够窄；主要结构问题是 24 个基座测试文件寄居 app/tests，以及 app conftest 导入构建器。迁移测试所有权；保留 TOML 数据协议与环境协议，避免把声明式配置误判成代码反向依赖。
