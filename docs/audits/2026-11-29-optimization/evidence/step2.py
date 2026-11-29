from pathlib import Path
p=Path('tools/builder/verify.py');s=p.read_text().replace('    EGG_DIR, EGG_NAME, egg_config,','    EGG_DIR, EGG_NAME, EggConfig, egg_config,');p.write_text(s)
for name,old,new in [('tools/builder/egg.py','import os\n',''),('tools/builder/egg.py','SALT_SIZE, TAG_SIZE, egg_tag','SALT_SIZE, egg_tag'),('tools/builder/config.py','    major, minor = int(probe[0]), int(probe[1])','    int(probe[0]), int(probe[1])  # 保留版本字段的整数校验。'),('tests/tools/test_merged_build.py','import hashlib\n',''),('tests/tools/test_optimization_fixes.py','from pathlib import Path\n',''),('tests/tools/test_pbs.py','import sys\n',''),('tests/tools/test_build_tool_compat.py','from builder.application_build import APP, extension_name, module_name, selected_sources','from builder.application_build import extension_name, module_name, selected_sources')]:
 p=Path(name);s=p.read_text();assert old in s,(name,old);p.write_text(s.replace(old,new,1))
p=Path('.github/workflows/validate.yml');s=p.read_text();marker='      - id: scope\n';assert s.count(marker)==1;s=s.replace(marker,'''      # 仅 scope 执行一次；Ruff 是开发二进制，不进入应用依赖或目标解释器。
      - name: Minimal syntax and undefined-name lint
        run: |
          python -m pip install ruff==0.17.6
          ruff check --isolated --select E9,F app/src tools tests conftest.py
'''+marker);p.write_text(s)
