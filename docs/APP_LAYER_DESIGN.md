当前接口：实现包 tools/builder，唯一配置表 tool.builder，变量 BUILDER_*；旧接口迁移见 CHANGELOG.md，无兼容回退。测试采用根 tests/app、tests/tools 与 tests/tools/builder，根 pytest.ini 唯一权威。下文迁移阶段为历史过程说明，不能替代当前测试布局。

# 应用边界与分阶段实施设计

此设计在代码修改前落盘。目标仅为 Widgets 模板，不涉及 Deva/QML。

- app 拥有 src、tests、resources 和 pyproject.toml.example；本机 pyproject.toml 保持原有忽略策略。复刻者提交 example 中产品配置，运行时副本可在 app 内生成。依赖 pin 不变。
- base 拥有 tools/builder、launcher、tests/tools、CI、根配置与 docs。base 读取应用声明，不要求 application、MVVM 或具体 Python 包名。
- 启动窄接口：tool.builder.entry 是相对 src 的 Python 脚本，默认 main.py；入口模块必须导出 main() 并返回退出码，自行装配应用；config.entry_source() 生成 from <entry_module> import main 的启动桥。launcher 保持嵌入执行、归档加载与退出码行为。
- 配置窄接口：app/pyproject.toml 的 project 元信息和 tool.builder 构建声明。app 可读取自己声明的 name，不 import builder。无需新配置系统。
- 资源窄接口：源码态 app/resources，打包态 BUILDER_HOME/resources；BUILDER_APP_NAME 提供打包展示名。BUILDER_HEADLESS=1 用于 GUI OK offscreen 验收。
- 测试窄接口：tests/app 只从固定 app/src 导入应用；tests/tools 独立导入 tools，跨层一致性测试归基座集成测试。根 pytest 收集双方，CI/编辑器同步路径。

## 阶段与文件

0. 审计和设计：docs/APP_LAYER_AUDIT.md、DEPENDENCY_REFS.txt、DESIGN.md；实测完整基线与启动再提交。
1. 测试所有权：24 个构建测试移至 tests/tools（深度相同，parents[2] 不变）；新增 tests/conftest.py；tests/app/conftest.py 不再读 builder.APP；test_app.py 的打包一致性断言迁至 tests/tools；pytest.ini、CI、编辑器路径更新。保留全部原断言。
2. 独立应用验证：应用名称读取允许在未生成本机配置时回退本应用 example；新增独立目录运行与更名入口打包契约回归，更新 README 和边界说明。不新增运行时依赖。
每阶段完整 pytest 与真实 Qt offscreen 均通过后，本地提交才进入下一阶段。

当前接口：BUILDER_* 环境变量、tool.builder TOML schema、main.py 默认入口，无需代码 shim。构建器测试命令使用 tests/tools；不保留转发文件以免重复收集。旧路径移除条件为本仓库 CI、编辑器与活动文档更新完成；历史原文保留在旧提交，当前引用使用现行路径。

## 验收清单

- [x] 只读依赖审计与可复核计数
- [x] 设计先于代码落盘
- [x] 每阶段全量 pytest 和 GUI OK；一阶段一提交
- [x] .tmp clone 中仅 app 修改名称、标识、入口并测试启动
- [x] .tmp clone 中同一合成基座补丁解耦前后合并比较；统计冲突文件和块
- [x] 最终干净状态、无 MERGE_HEAD；不 push/tag/remote/pin/root 安装

合并演练只证明选定合成补丁可合并，不声称未来任意上游更新零冲突。主树不执行 merge。

## 演练反馈追加阶段 3（实施前记录）

自定义 product/start.py 复刻在旧基线触发 test_source_selection_is_layout_agnostic 对 main 的硬断言；同时复核发现 audit_regressions / optimization_fixes 混有 MVVM 用例。追加阶段：两文件中的应用用例移回 tests/app 独立文件（保留函数和参数化不变），构建器模块发现改用临时 src fixture。全量门禁及 app/base 分开执行验证后单独提交，再恢复演练。旧基线的更名测试失败保留为证据，不改写旧基线代码。

当前配置读取只识别 `tool.builder`；未知工具表直接忽略，没有旧表专用判断、报错或迁移。未配置项按现有默认值执行，普通构建错误仍正常报告。
