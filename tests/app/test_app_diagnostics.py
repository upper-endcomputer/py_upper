#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_app_diagnostics.py
@时间    :2026/11/29 22:03:22
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证应用日志隐藏凭据和用户目录，同时保留错误类型、帧和非敏感信息。
'''

import pytest
from utils.diagnostics import redact, report_exception


@pytest.mark.parametrize('text,secret', [
    ('token=abc status=503','abc'), ('password: "a b" code=42','a b'),
    ('Authorization=Bearer bearer-secret status=503','bearer-secret'),
    ('api_key=hello','hello'), ('api key: hello','hello'),
    ('Cookie: sid=abc; session=def','abc'), ('Authorization: Bearer xyz','xyz'),
    ('{"token": "json-secret"}', 'json-secret'),
    ('/home/alice/project/file.py', 'alice'), ('C:\\Users\\Bob\\file.py','Bob'),
])
def test_sensitive_values(text, secret):
    assert secret not in redact(text)


@pytest.mark.parametrize('text', ['status=503 code=42', 'token_count=120', 'passwordless enabled', '/opt/app/file.py'])
def test_preserve_diagnostics(text):
    assert redact(text) == text


def test_exception_frames(capsys):
    try:
        raise ValueError('token=hidden status=503')
    except ValueError as error:
        report_exception('request failed', error)
    result = capsys.readouterr().out
    assert 'hidden' not in result
    assert 'ValueError' in result and 'test_exception_frames' in result and 'status=503' in result


def test_callback_failure_is_sanitized(capsys):
    from mvvm.core.command import RelayCommand
    from mvvm.core.observable import ObservableProperty
    def fail(*args):
        raise RuntimeError('password=hidden code=42')
    RelayCommand(fail).execute()
    prop = ObservableProperty(0)
    prop.subscribe(fail)
    prop.set_value(1)
    result = capsys.readouterr().out
    assert 'hidden' not in result and result.count('RuntimeError') == 2
