"""Passive delivery diagnostics. No extra network calls, no changes to evidence or approval."""
from __future__ import annotations
import http.client
import socket
import ssl
import urllib.error
import urllib.parse
from . import connection
from .core import ORIGINS

LABEL={
    'dns':'Не удалось определить адрес (DNS)',
    'tcp':'Не установлено соединение (TCP)',
    'certificate':'Сертификат сервера не подтверждён',
    'tls':'Не завершено соединение TLS',
    'response':'Нет полного ответа сервера',
    'read':'Чтение прервано или превышен срок чтения',
    'content':'Содержимое не прошло проверку',
    'limit':'Лимит попытки исчерпан',
    'internal':'Не удалось прочитать или сохранить данные',
}
# Curl is already used by the downloader only with normal TLS verification.
CURL_CODES={6:'dns',7:'tcp',18:'read',28:'response',35:'tls',51:'certificate',60:'certificate',
            52:'response',56:'read',63:'content'}


def classify(error, *, reading=False):
    cause=error.reason if isinstance(error,urllib.error.URLError) else error
    if isinstance(cause,ssl.SSLCertVerificationError):return 'certificate'
    if isinstance(cause,ssl.SSLError):return 'tls'
    if isinstance(cause,socket.gaierror):return 'dns'
    if isinstance(cause,(connection.NoConnection,ConnectionRefusedError)):return 'tcp'
    if isinstance(cause,ValueError):return 'content'
    if reading or isinstance(cause,(http.client.IncompleteRead,EOFError)):return 'read'
    if isinstance(cause,(ConnectionError,TimeoutError,http.client.HTTPException)):return 'response'
    return 'internal'


def note(url,kind,number=0):
    """Only trusted labels, whitelisted hosts and numeric HTTP statuses belong in CI logs."""
    try:
        host=urllib.parse.urlsplit(url).netloc
        if host not in ORIGINS:return
        if kind=='http' and type(number) is int and 100<=number<600:
            label=f'HTTP {number}'
        elif kind in LABEL:
            label=LABEL[kind]
        else:return
        print(f'Источник · {host} · {label}',flush=True)
    except (OSError,TypeError,ValueError):
        # Logging is observational. Losing stdout must not change the original exception.
        return


def failed_section(events,exc,why):
    # The downloader has already explained transport failures. Here distinguish
    # downstream extraction/validation from a network failure or time budget.
    if not events or any(e.get('error') for e in events):return
    if why=='format':kind='content'
    elif isinstance(exc,TimeoutError):kind='limit'
    else:return
    urls={urllib.parse.urlsplit(e['url']).netloc:e['url'] for e in events if e.get('url')}
    if len(urls)==1:note(next(iter(urls.values())),kind)


def network_phase(events, stopped):
    """Distinguish a real stop from no successful response. Never guess from a zero count."""
    if stopped:
        return 'paused'
    if events and all(e.get('error') and e.get('phase') == 'connect'
                      and not e.get('mixedFailure') and 'status' not in e for e in events):
        return 'tcp'
    return 'network'


def attempt_summary(steps, phases):
    """Only local labels. No external strings, dates inferred from the clock or user data."""
    from .dailylog import STEPS, TITLES
    if set(steps) != set(STEPS):
        return ''
    categories = {
        'paused': 'Сверка остановлена после нескольких сбоев одного сервера',
        'tcp': 'Не удалось установить соединение с сервером',
        'network': 'Не получены все данные раздела',
        'check': 'Требуется проверить полученные данные',
        'review': 'Есть изменения для сверки'
    }
    groups = {k: [] for k in categories}
    for k in STEPS:
        row = steps[k]
        if row['state'] == 'ok':
            continue
        label = 'review' if row['state'] == 'review' else 'check'
        if row['state'] == 'error' and row['reason'] == 'network':
            phase = phases.get(k)
            label = phase if phase in ('tcp', 'paused') else 'network'
        groups[label].append(TITLES[k])
    if not any(groups.values()):
        return ''
    lines = ['### Что помешало завершить сверку', '']
    for key, label in categories.items():
        if groups[key]:
            lines.append(f"- **{label}** — " + ', '.join(groups[key]) + '.')
    if groups['paused']:
        lines += ['', 'Разделы, где проверка остановилась, нужно запросить заново при следующем полном обходе.']
    return '\n'.join(lines)


def report_attempt(steps, phases):
    """Append a diagnostic only for this repository's Actions step. Never gate release on it."""
    import os
    env = os.environ
    if (env.get('GITHUB_ACTIONS') != 'true' or not env.get('GITHUB_STEP_SUMMARY')
            or env.get('GITHUB_REPOSITORY') != 'sochinecpo-ctrl/import-pro-data'):
        return
    try:
        body = attempt_summary(steps, phases)
        if body:
            with open(env['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as target:
                target.write(body + '\n\n')
    except (OSError, KeyError, TypeError, ValueError):
        return
