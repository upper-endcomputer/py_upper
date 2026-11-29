from pathlib import Path
import re
policy = """
### CI 验证与外部边界（第9轮）

每次 push、PR、手动与定时触发都执行完整验证，不设置分支、tag、路径过滤。`CI / required` 等待全部版本腿、八个原生腿与七目标汇总；没有允许失败的腿。nightly 仍由 GitHub 从默认分支加载，develop 上存在 cron 不代表 main 已部署。

版本矩阵由 `actions/python-versions` 的官方安装清单生成：对 Ubuntu 22.04 x64 可安装的每个 CPython 次版本选最新补丁，包含 alpha/beta/rc，不按 `stable` 字段截断。当前解析为 **3.7.17、3.8.18、3.9.25、3.10.22、3.11.18、3.12.16、3.13.18、3.14.10、3.15.2、3.16.0-alpha.2**。每腿运行完整 `tests` 和独立应用副本并上传 JUnit/日志；解析成功不等于测试通过，真实验收结果见本轮报告及 run。

原生构建宿主和汇总采用清单中最新可安装版本，当前 3.16.0-alpha.2。Windows 3.8.10 专项额外安装目标兼容的 Cython 翻译器：pip 按该解释器的 Requires-Python 解析，不设置 Cython 版本区间；主宿主仍为最新版本。默认 GUI runtime 按最新 PySide6 的 Requires-Python 解析，当前为 3.15.2。模板中的精确 runtime 是可编辑的构建输入，不是支持版本上限。

依赖声明不固定 pip、pytest、Cython、setuptools、tomli、PySide6、pyserial、bleak、qasync 和 PySide2 的版本；pip 根据运行解释器、平台与上游元数据选可安装版本。PySide6 与 shiboken6 必须一致且等于安装元数据，GUI、qasync 事件循环、串口回环和 BLE API 冒烟不放行。应用模板不写 requires-python，不据此宣称任意 Python 可用。

当前外部事实：PySide6 6.12.0 要求 Python `>=3.10,<3.16`，macOS wheel 要求 ≥14，Linux x64/ARM64 的 glibc 基线分别为 2.34/2.39，且无 win32 wheel。Windows x86 保留真实32位工具链/launcher/runtime验证，Qt5/Python3.8专项也保留。3.7 SDK 缺 PEP587 隔离初始化 API，因此不把3.7宿主测试通过当成3.7打包目标已可用。macOS13托管runner退役，macOS14最低系统实机验证未做，不能用新系统CI替代。

工作流不再设置 concurrency group 或 max-parallel，旧run不被新push取消；并发受账户配额和runner容量约束。托管job上限360分钟、公开仓库artifact上限90天仍由平台限制，不等于无限。移除group后，其100个pending的组内队列规则不再适用。fail-fast=false保留，避免失败腿取消其余验证；fetch-depth=0下载完整历史。

HTTP超时/重试与缓存数量不再有项目默认上限；操作者可显式配置，磁盘和等待成本自行承担。安全输入验证、归档路径/摘要、ABI/架构、活跃缓存租约、依赖闭包、必须产出七目标的断言继续执行。它们保证正确性，不作为“外部配额”伪装，也不随解除调度/版本政策删除。
"""
p=Path('README.md');s=p.read_text();s=s[:s.index('### CI 验证频率')]+policy;s=s.replace('当前实测矩阵为 Python 3.8–3.15.2','版本矩阵从官方可安装清单生成（包含预发布，验收状态见下文）');p.write_text(s)
p=Path('docs/DEVELOPMENT_GUIDE.md');s=p.read_text();s=s[:s.index('### CI 调度与重复工作')]+policy
s=s.replace('宿主 Python（Build Tool 运行的解释器，当前实测 3.8–3.15）','宿主 Python（Build Tool 解释器，版本取官方安装清单）').replace('不设项目声明下限；当前固定 Cython 依赖要求 Python ≥3.8，实测范围为 3.8–3.15。选择顺序：','不设项目版本范围；依赖按运行解释器解析可安装版本，实测结果见CI章节。选择顺序：')
a=s.index('CI（`.github/workflows/validate.yml`）分两层：');b=s.index('GitHub 的 schedule',a);s=s[:a]+policy+'\n'+s[b:]
s=re.sub(r'切换顺序：[^\n]+','必需检查名保持 `CI / required`；实际保护规则需管理员权限回读确认，不以工作流成功冒充远端设置已修改。',s)
s=s.replace('默认 `0.16.0`','默认跟随官方 `master`').replace('"PySide6==6.12.0"','"PySide6"');p.write_text(s)
p=Path('docs/CONFIGURATION_REFERENCE.md');s=p.read_text();a=s.find('Python 新版本接入：');s=s[:a]+policy if a>=0 else s+policy;s=s.replace('"PySide6==6.12.0"','"PySide6"');p.write_text(s)
