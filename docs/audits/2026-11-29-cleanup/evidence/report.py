import json, subprocess, os
from pathlib import Path
R=Path.cwd(); C=R/'.tmp/cleanup'; s=json.loads((C/'state.json').read_text()); i=json.loads((C/'inventory.json').read_text())
assert 'after_status' in s, 'cleanup not finished'
before=i['raw'][2]['output']; after=subprocess.check_output(['git','status','--porcelain'],text=True)
missing=[x['path'] for x in s['keep']+s['recent'] if not os.path.lexists(R/x['path'])]
left=[x['path'] for x in s['deleted'] if os.path.lexists(R/x['path'])]
assert not missing,(len(missing),missing[:5]); assert not left,left[:5]
assert after==before, 'Git status changed; stop'
assert not any(x['path']==s['latest'] or x['path'].startswith(s['latest']+'/') or x['path']==s['latest_report'] for x in s['deleted'])
size=sum(x['allocated_bytes'] for x in s['deleted']); count=sum(x['entries'] for x in s['deleted'])
lines=['# py_upper .tmp 清理报告','',f"清理时间：{s['start_utc']} 至 {s['finish_utc']}。时间统一以 UTC 解释；原始 shell 输出采用主机 +08:00 时区。",'',f"删除 {len(s['deleted'])} 个逐项校验路径，合计 {count} 个文件系统条目；删除前分配空间合计 {size} 字节（{size/1024**3:.3f} GiB）。此值是路径分配空间累计，硬链接、并发写入及本报告新增占用会影响净空间差。",'', '## 验收清单','', '- [x] pwd -P 与 Git 根目录均为指定 py_upper 仓库。','- [x] 仅删除根 .tmp 内路径；工作区扫描未发现根 .tmp 之外的其他实体 .tmp 目录；不遍历仓库符号链接。','- [x] 最新轮次与最新 REPORT 按编号/mtime 选择；不合并报告。','- [x] 最近30分钟条目、库环境存疑项、越界链接保留。','- [x] 每个删除路径执行 realpath 和 git ls-files --error-unmatch 检查；删除前复查整棵子树元数据。','- [x] Git 状态前后一致；保留/近期清单全部仍存在；已删除路径全部不存在。','- [x] 未改源码、依赖；未构建、测试、提交、推送、打 tag 或重启服务。','- [x] 本轮唯一新增目录为 .tmp/cleanup。','', '## 范围与规则', '', f"最新轮次：`{s['latest']}`，初始 mtime `{s['latest_mtime']}`。最新总报告：`{s['latest_report']}`。round9 内无 REPORT*.md，故保留顶层按 mtime 最新报告。",'',f"在用保护下限：`{s['cutoff_utc']}`。近期目录整棵保留；被保护子项的祖先目录也保留。",'', '根 .tmp 由 `.gitignore:10:.tmp/` 忽略；git ls-files .tmp 为空，无被跟踪临时文件。', '', '没有发现名为 wm 的目录。发现的 usr/lib 环境目录按存疑保留，详见清单。atime 仅表示访问时间，不能据此声称最后实际使用时间；无法从现有证据确定最后使用时间。最新报告明确引用 ci-audit/venv 进行 round9 测试；actionlint 也用于最新轮次，均保留。', '', '## 保留清单（路径 / mtime / 原因）','']
for x in s['keep']: lines.append(f"- `{x['path']}` | {x['mtime']} | {x['reason']}")
lines+=['','## 最近30分钟条目（全部保留）','']
for x in s['recent']: lines.append(f"- `{x['path']}` | {x['mtime']}")
lines+=['','## 删除清单（路径 / 分配字节 / 条目数）','']
for x in s['deleted']: lines.append(f"- `{x['path']}` | {x['allocated_bytes']} bytes | {x['entries']}")
lines+=['','## 跳过项','']
for x in s['skipped']: lines.append('- '+json.dumps(x,ensure_ascii=False))
lines+=['','## 原始盘点输出','']
for x in i['raw']: lines+=['```text','$ '+x['command'],x['output'].rstrip(),'```','']
lines+=['## Git 状态前后对照','','```text','$ git status --porcelain # BEFORE',before or '(无输出)','$ git status --porcelain # AFTER',after or '(无输出)','```','','结论：完全一致。无因清理产生的 Git 状态差异。','','## 清理日志与空间核验','','完整逐项删除输出见同目录 deletion.log；inventory.json 保留初始原始输出，state.json 保留结构化清单。','']
report=C/'REPORT.md'; report.write_text('\n'.join(lines))
post_h=subprocess.check_output(['du','-sh','.tmp'],text=True).strip(); post_b=subprocess.check_output(['du','-s','-B1','.tmp'],text=True).strip()
with report.open('a') as f: f.write('\n```text\n清理前（初始原始输出）：'+i['raw'][3]['output'].strip()+'\n删除前（字节，含盘点凭据）：'+s['before_bytes']+'\n清理后（报告已落盘）：'+post_h+'\n清理后（字节）：'+post_b+'\n```\n最后一次报告追加可能增加数 KiB；并行审计写入也可能使占用继续变化。\n')
summary={'deleted_paths':len(s['deleted']),'deleted_entries':count,'deleted_allocated_bytes':size,'before_bytes':s['before_bytes'],'after_bytes':post_b,'after_human':post_h,'skipped':len(s['skipped']),'status_equal':before==after,'missing_retained':missing,'remaining_deleted':left}
(C/'verification.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)); print(json.dumps(summary,ensure_ascii=False,indent=2))
