#!/usr/bin/env python3
"""Ubuntu x86 CPU/NX validation, with optional supported BIOS command adapter.

Standard library only. No undocumented firmware writes. See --help and --example-config.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
from pathlib import Path
import platform
import re
import shlex
import subprocess
import sys
import tempfile

STATE_DIR = Path('/var/lib/cpu-nx-validation')
BOOT_ID = Path('/proc/sys/kernel/random/boot_id')


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def run(argv, timeout=30):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, '', str(e)


def read(path):
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace').strip()
    except OSError:
        return None


def cpu_inventory():
    raw = read('/proc/cpuinfo') or ''
    blocks = []
    for chunk in re.split(r'\n\s*\n', raw):
        fields = dict((k.strip(), v.strip()) for line in chunk.splitlines() if ':' in line for k, v in [line.split(':', 1)])
        if 'processor' in fields:
            blocks.append(fields)
    first = blocks[0] if blocks else {}
    rc, out, _ = run(['lscpu', '-J'])
    topology = {}
    if rc == 0:
        try:
            topology = {str(x['field']).rstrip(':'): x.get('data') for x in json.loads(out)['lscpu']}
        except (ValueError, KeyError, TypeError):
            pass
    flagsets = [set(x.get('flags', '').split()) for x in blocks]
    return {
        'vendor': first.get('vendor_id'), 'model_name': first.get('model name'),
        'family': first.get('cpu family'), 'model': first.get('model'),
        'stepping': first.get('stepping'), 'microcode': first.get('microcode'),
        'architecture': platform.machine(), 'logical_processors': len(blocks),
        'nx_flag_all_visible_cpus': bool(flagsets) and all('nx' in x for x in flagsets),
        'nx_flag_any_visible_cpu': any('nx' in x for x in flagsets),
        'sockets': topology.get('Socket(s)'), 'cores_per_socket': topology.get('Core(s) per socket'),
        'threads_per_core': topology.get('Thread(s) per core'),
        'cpu_mhz_sample': first.get('cpu MHz'), 'kernel': platform.release(),
        'board_vendor': read('/sys/class/dmi/id/board_vendor'),
        'board_name': read('/sys/class/dmi/id/board_name'),
        'bios_version': read('/sys/class/dmi/id/bios_version'),
        'bios_date': read('/sys/class/dmi/id/bios_date'),
    }


def nx_evidence():
    # Only current boot, avoiding stale kernel messages from previous boots.
    rc, log, err = run(['journalctl', '-k', '-b', '--no-pager', '-o', 'cat'], 25)
    if rc != 0:
        rc, log, err = run(['dmesg'], 25)
    if rc != 0:
        return {'status': 'ERROR', 'reason': 'Kernel log inaccessible: ' + err, 'lines': []}
    lines = [s for s in log.splitlines() if re.search(r'NX\s*\(Execute Disable\)', s, re.I)]
    active = any(re.search(r'NX\s*\(Execute Disable\)\s*protection\s*:\s*active', s, re.I) for s in lines)
    missing = any(re.search(r'NX\s*\(Execute Disable\)\s*protection\s+missing\s+in\s+CPU', s, re.I) for s in lines)
    if active and missing:
        status, reason = 'ERROR', 'Conflicting active/missing messages'
    elif active:
        status, reason = 'active', 'Kernel reports NX protection active'
    elif missing:
        status, reason = 'missing', 'Kernel reports NX protection missing'
    else:
        status, reason = 'ERROR', 'No conclusive kernel NX protection message'
    return {'status': status, 'reason': reason, 'lines': lines[:100]}


def verify(expected):
    evidence = nx_evidence()
    observed = evidence['status']
    if observed == 'ERROR':
        verdict = 'ERROR'
    else:
        verdict = 'PASS' if observed == ('active' if expected == 'enable' else 'missing') else 'FAIL'
    return {'time': now(), 'expected': expected, 'result': verdict, 'evidence': evidence,
            'cpu': cpu_inventory(), 'boot_id': read(BOOT_ID)}


def save_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
        tmp = f.name
    os.replace(tmp, path)


def report(output, data):
    base = Path(output)
    base.parent.mkdir(parents=True, exist_ok=True)
    save_json(str(base) + '.json', data)
    rows = data.get('tests', [])
    if not rows and 'result' in data:
        rows = [data]
    with open(str(base) + '.csv', 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['time', 'expected', 'result', 'reason', 'boot_id', 'cpu', 'board', 'bios'])
        for x in rows:
            cpu = x.get('cpu', {})
            writer.writerow([x.get('time'), x.get('expected'), x.get('result'),
                             x.get('evidence', {}).get('reason'), x.get('boot_id'),
                             cpu.get('model_name'), cpu.get('board_name'), cpu.get('bios_version')])
    cells = ''.join('<tr>' + ''.join('<td>' + html.escape(str(value or '')) + '</td>' for value in
                  (x.get('time'), x.get('expected'), x.get('result'), x.get('evidence', {}).get('reason'))) + '</tr>' for x in rows)
    page = ('<!doctype html><html><head><meta charset="utf-8"><title>CPU NX Validation</title>'
            '<style>body{font-family:sans-serif;margin:2rem}table{border-collapse:collapse}td,th{border:1px solid #aaa;padding:.6rem}</style>'
            '</head><body><h1>CPU NX Validation</h1><p>Overall: ' + html.escape(str(data.get('status', data.get('result', 'N/A')))) +
            '</p><table><tr><th>Time</th><th>Expected</th><th>Result</th><th>Reason</th></tr>' + cells + '</table></body></html>')
    Path(str(base) + '.html').write_text(page, encoding='utf-8')


EXAMPLE = {
    'read_command': ['/usr/local/bin/approved-nx-bios-tool', 'get-nx'],
    'write_command': ['/usr/local/bin/approved-nx-bios-tool', 'set-nx', '{value}'],
    'read_enabled': 'enabled', 'read_disabled': 'disabled',
    'write_enabled': 'enabled', 'write_disabled': 'disabled',
}


class BiosAdapter:
    def __init__(self, filename):
        config = json.loads(Path(filename).read_text(encoding='utf-8'))
        for key in EXAMPLE:
            if key not in config:
                raise ValueError('Missing BIOS adapter config key: ' + key)
        for key in ('read_command', 'write_command'):
            if not isinstance(config[key], list) or not config[key] or not all(isinstance(v, str) and v for v in config[key]):
                raise ValueError(key + ' must be a nonempty argv list')
        self.config = config

    def read_nx(self):
        rc, out, err = run(self.config['read_command'])
        if rc != 0:
            raise RuntimeError('BIOS read failed: ' + err)
        observed = out.strip().lower()
        if observed == str(self.config['read_enabled']).strip().lower():
            return 'enable'
        if observed == str(self.config['read_disabled']).strip().lower():
            return 'disable'
        raise RuntimeError('Unknown BIOS read response: ' + repr(out[:200]))

    def write_nx(self, value):
        if value not in ('enable', 'disable'):
            raise ValueError('invalid NX state')
        replacement = str(self.config['write_enabled' if value == 'enable' else 'write_disabled'])
        args = [x.replace('{value}', replacement) for x in self.config['write_command']]
        rc, _, err = run(args, 60)
        if rc != 0:
            raise RuntimeError('BIOS write failed: ' + err)


def state_path(workdir):
    return Path(workdir) / 'state.json'


def reboot():
    rc, _, err = run(['systemctl', 'reboot'], 10)
    if rc != 0:
        raise RuntimeError('Reboot command failed: ' + err)


def service_text(script, workdir, config):
    cmd = ' '.join(shlex.quote(x) for x in [sys.executable, str(script), 'resume', '--workdir', str(workdir), '--config', str(config)])
    return ('[Unit]\nDescription=CPU NX Validation Resume\nAfter=multi-user.target\n'
            '[Service]\nType=oneshot\nExecStart=/bin/sh -c ' + shlex.quote(cmd) + '\n'
            'TimeoutStartSec=180\n[Install]\nWantedBy=multi-user.target\n')


def automatic(args):
    if os.geteuid() != 0:
        raise RuntimeError('Auto mode requires root')
    wd = Path(args.workdir).resolve()
    wd.mkdir(parents=True, exist_ok=True)
    statefile = state_path(wd)
    adapter = BiosAdapter(args.config)
    if args.action == 'start':
        if statefile.exists():
            raise RuntimeError('Existing state: finish/recover it before starting a new run')
        cpu = cpu_inventory()
        if cpu['vendor'] != 'AuthenticAMD' or 'ASUS' not in (cpu['board_vendor'] or '').upper() and 'ASUSTEK' not in (cpu['board_vendor'] or '').upper():
            raise RuntimeError('Auto mode restricted to identified ASUS AMD platform')
        original = adapter.read_nx()
        state = {'status': 'RUNNING', 'phase': 'set_enable', 'original': original,
                 'platform': cpu, 'tests': [], 'reboots': 0, 'max_reboots': 5, 'last_boot': read(BOOT_ID),
                 'created': now(), 'errors': []}
        save_json(statefile, state)
    else:
        if not statefile.exists():
            raise RuntimeError('No saved test state to resume')
        state = json.loads(statefile.read_text(encoding='utf-8'))
        if state.get('status') in ('COMPLETE', 'RESTORE_FAILED'):
            print('Test already finished:', state['status'])
            return
    # One transition per invocation. Never repeat a firmware write just because boot was delayed.
    phase = state['phase']
    try:
        if phase in ('set_enable', 'set_disable', 'set_restore'):
            target = ('enable' if phase == 'set_enable' else 'disable' if phase == 'set_disable' else state['original'])
            # Store waiting state before writing to prevent duplicate write after crash.
            state['phase'] = {'set_enable': 'wait_enable', 'set_disable': 'wait_disable', 'set_restore': 'wait_restore'}[phase]
            state['last_boot'] = read(BOOT_ID)
            save_json(statefile, state)
            adapter.write_nx(target)
            state['reboots'] += 1
            save_json(statefile, state)
            reboot()
            print('Reboot requested for', target)
            return
        if phase.startswith('wait_'):
            boot = read(BOOT_ID)
            if boot == state['last_boot']:
                print('Awaiting a new boot; no duplicate BIOS writes')
                return
            target = ('enable' if phase == 'wait_enable' else 'disable' if phase == 'wait_disable' else state['original'])
            observed = adapter.read_nx()
            test = verify(target)
            test['bios_readback'] = observed
            if observed != target:
                test['result'] = 'FAIL'
                test['evidence']['reason'] += '; BIOS readback mismatch'
            state['tests'].append(test)
            if phase == 'wait_enable':
                state['phase'] = 'set_disable' if test['result'] == 'PASS' else 'set_restore'
            elif phase == 'wait_disable':
                state['phase'] = 'set_restore'
            else:
                state['phase'] = 'complete'
            save_json(statefile, state)
            if state['phase'] != 'complete':
                automatic(args)
                return
        if state['phase'] == 'complete':
            # Restore must pass both BIOS readback and kernel evidence.
            restored = bool(state['tests']) and state['tests'][-1]['result'] == 'PASS'
            state['status'] = ('PASS' if restored and all(x['result'] == 'PASS' for x in state['tests']) else
                               'FAIL' if restored else 'RESTORE_FAILED')
            state['completed'] = now()
            save_json(statefile, state)
            report(wd / 'nx_validation_report', state)
            print('Overall:', state['status'], '; reports in', wd)
    except Exception as exc:
        state['errors'].append(now() + ' ' + str(exc))
        # On any error, try restoration if the original state is known.
        if state['phase'] not in ('set_restore', 'wait_restore', 'complete'):
            state['phase'] = 'set_restore'
            state['status'] = 'RECOVERY_REQUIRED'
        else:
            state['status'] = 'RESTORE_FAILED'
        save_json(statefile, state)
        report(wd / 'nx_validation_report', state)
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action', nargs='?', choices=['info', 'check', 'start', 'resume', 'example-config', 'service'], default='info')
    p.add_argument('--expected', choices=['enable', 'disable'])
    p.add_argument('--output', default='cpu_nx_report')
    p.add_argument('--config', help='Approved BIOS command adapter JSON (required for auto mode)')
    p.add_argument('--workdir', default=str(STATE_DIR))
    args = p.parse_args()
    try:
        if args.action == 'example-config':
            print(json.dumps(EXAMPLE, indent=2))
        elif args.action == 'service':
            if not args.config:
                p.error('--config required for service')
            print(service_text(Path(__file__).resolve(), Path(args.workdir).resolve(), Path(args.config).resolve()))
        elif args.action == 'info':
            data = {'time': now(), 'cpu': cpu_inventory()}
            report(args.output, data)
            print(json.dumps(data, indent=2, ensure_ascii=False))
        elif args.action == 'check':
            if not args.expected:
                p.error('--expected required for check')
            data = verify(args.expected)
            report(args.output, data)
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return {'PASS': 0, 'FAIL': 1, 'ERROR': 2}[data['result']]
        else:
            if not args.config:
                p.error('--config required for automatic mode')
            automatic(args)
    except Exception as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
