# -*- coding: utf-8 -*-
"""한글 고수 설치: 필요한 파이썬 꾸러미를 깔고, 내 컴퓨터의 AI 도구가 스킬을 찾는 폴더에 넣는다.

    python3 install.py              # 꾸러미 설치 + 스킬 폴더에 복사(Claude Code, Codex, Gemini CLI 등)
    python3 install.py --list       # 어디에 넣을지 보기만
    python3 install.py --only claude          # 한 곳만(claude, agents)
    python3 install.py --link       # 복사 대신 이 폴더를 가리키는 링크(이 폴더를 고치거나 git pull하면 바로 반영)
    python3 install.py --no-pip     # 꾸러미 설치를 건너뜀
    python3 install.py --uninstall  # 넣은 스킬 폴더를 지움
    python3 install.py --check      # 준비 점검: 파이썬, 꾸러미, 스킬 폴더, 쪽 채움 렌더러가 갖춰졌는지와 할 일

넣는 곳
    claude   ~/.claude/skills/hangeul-gosu   Claude Code(터미널, VS Code·JetBrains 확장, 데스크톱 앱의 Code)
    agents   ~/.agents/skills/hangeul-gosu   공개 표준(Agent Skills) 폴더: Codex(CLI·앱·IDE), Gemini CLI, 그 밖에 이 폴더를 읽는 에이전트

윈도·맥·리눅스 모두 같은 명령이다(윈도는 python 또는 py -3).
"""
import os, sys, shutil, subprocess
for _s in (sys.stdout, sys.stderr):      # 윈도 기본 코드 페이지(cp949)에서도 한글 출력이 깨지지 않게
    if hasattr(_s, 'reconfigure'): _s.reconfigure(encoding='utf-8', errors='replace')

ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = 'hangeul-gosu'
HOME = os.path.expanduser('~')
TARGETS = {
    'claude': (os.path.join(HOME, '.claude', 'skills', NAME), 'Claude Code'),
    'agents': (os.path.join(HOME, '.agents', 'skills', NAME), 'Codex · Gemini CLI · Agent Skills 표준 폴더를 읽는 에이전트'),
}
SKIP_DIRS = {'.git', 'dist', 'out', '__pycache__', '.github', 'node_modules'}
SKIP_PATHS = {os.path.join('docs', 'images'), os.path.join('samples', 'out')}


def say(*a):
    print(*a, flush=True)


def ignore(d, names):
    rel = os.path.relpath(d, ROOT)
    out = set()
    for n in names:
        p = os.path.normpath(os.path.join(rel, n))
        if n in SKIP_DIRS or p in SKIP_PATHS or n.endswith('.pyc') or n.endswith('.render'):
            out.add(n)
    return out


def pip_install():
    req = os.path.join(ROOT, 'requirements.txt')
    wheels = os.path.join(ROOT, 'wheels')
    base = [sys.executable, '-m', 'pip', 'install', '-q', '-r', req]
    tries = [base, base + ['--user']]
    if os.path.isdir(wheels):      # 인터넷이 막힌 곳: 오프라인 묶음의 wheel
        tries.insert(0, [sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--find-links', wheels, '-r', req])
    for cmd in tries:
        r = subprocess.run(cmd, capture_output=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
        if r.returncode == 0:
            say('  꾸러미 설치 완료')
            return True
    say('  꾸러미를 설치하지 못했습니다. 다음 명령을 직접 실행해 주세요:')
    say(f'    {sys.executable} -m pip install -r "{req}"')
    say('  (가상 환경을 쓰거나, 리눅스에서 막히면 --user 또는 --break-system-packages를 붙입니다)')
    return False


def same(path):
    try:
        return os.path.samefile(path, ROOT)
    except OSError:
        return False


def remove(path):
    if os.path.islink(path) or os.path.isfile(path):
        os.remove(path)
    elif os.path.isdir(path):
        shutil.rmtree(path)


def place(path, link):
    if same(path):
        say(f'  {path}: 이 폴더 자체라서 그대로 둡니다')
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.lexists(path):
        remove(path)
    if link:
        try:
            os.symlink(ROOT, path, target_is_directory=True)
            say(f'  링크: {path} → {ROOT}')
            return
        except OSError:
            say('  링크를 만들 수 없어(윈도는 관리자 권한이나 개발자 모드가 필요) 복사합니다')
    shutil.copytree(ROOT, path, ignore=ignore)
    say(f'  복사: {path}')


PKGS = [('lxml', 'lxml'), ('PIL', 'Pillow'), ('resvg_py', 'resvg-py'), ('qrcode', 'qrcode'), ('numpy', 'numpy'), ('olefile', 'olefile'),
        ('pypdf', 'pypdf'), ('xlrd', 'xlrd')]


def check():
    """준비 점검: 무엇이 갖춰졌고 무엇을 하면 되는지 한 화면에 보인다."""
    import importlib
    todo = []
    ok_py = sys.version_info >= (3, 10)
    say(f'파이썬 {sys.version.split()[0]}: ' + ('맞음' if ok_py else '3.10 이상이 필요'))
    if not ok_py:
        todo.append('파이썬 3.10 이상 설치: https://www.python.org/downloads/')
    miss = []
    for mod, pkg in PKGS:
        try:
            importlib.import_module(mod)
        except Exception:
            miss.append(pkg)
    say('꾸러미: ' + ('모두 있음' if not miss else '없음 ' + ', '.join(miss)))
    if miss:
        todo.append(f'{sys.executable} -m pip install -r "{os.path.join(ROOT, "requirements.txt")}"')
    for k, (p, who) in TARGETS.items():
        say(f'스킬 폴더({who}): ' + ('있음' if os.path.lexists(p) else '없음'))
    if not any(os.path.lexists(p) for p, _ in TARGETS.values()):
        todo.append('python3 install.py  (스킬 폴더에 넣기)')
    www = os.path.join(ROOT, 'tools', 'rhwp_www')
    has_r = os.path.exists(os.path.join(www, 'rhwp.js'))
    try:
        importlib.import_module('playwright')
        has_pw = True
    except Exception:
        has_pw = False
    has_cmd = bool(os.environ.get('GOSU_RENDER_CMD'))      # 다른 쪽 그리기 명령(refs/external-tools.md)
    say('쪽 채움 렌더러: ' + ('있음(GOSU_RENDER_CMD)' if has_cmd else '있음' if (has_r and has_pw) else '없음(없어도 문서는 만들어지고, 쪽 끝은 한글에서 확인)'))
    if not (has_cmd or (has_r and has_pw)):
        todo.append('쪽을 아래까지 자동으로 채우려면: bash tools/setup_renderer.sh')
    say('')
    if todo:
        say('할 일')
        for t in todo:
            say('  ' + t)
    else:
        say('준비가 끝났습니다. 쓰는 AI에서 "이 자료로 보고서를 한글 파일로 만들어 줘"처럼 부탁하세요.')
    return not todo


def main(argv):
    only = None
    if '--only' in argv:
        only = [x.strip() for x in argv[argv.index('--only') + 1].split(',') if x.strip()]
        bad = [x for x in only if x not in TARGETS]
        if bad:
            sys.exit(f'--only에 쓸 수 있는 이름: {", ".join(TARGETS)} (받은 값: {", ".join(bad)})')
    keys = only or list(TARGETS)
    if '--check' in argv:
        sys.exit(0 if check() else 1)
    if '--list' in argv:
        for k in keys:
            p, who = TARGETS[k]
            say(f'{k:7s} {p}  ({who}){"  [있음]" if os.path.lexists(p) else ""}')
        return
    if '--uninstall' in argv:
        for k in keys:
            p, _ = TARGETS[k]
            if os.path.islink(p) or (os.path.lexists(p) and not same(p)):      # 링크는 지우고, 이 폴더 자체는 남긴다
                remove(p); say(f'지움: {p}')
        return
    say('한글 고수 설치')
    if sys.version_info < (3, 10):
        sys.exit('파이썬 3.10 이상이 필요합니다.')
    if '--no-pip' not in argv:
        say('1) 파이썬 꾸러미')
        pip_install()
    say('2) 스킬 폴더')
    for k in keys:
        place(TARGETS[k][0], '--link' in argv)
    say('')
    say('설치했습니다. 쓰는 AI에서 이렇게 부탁해 보세요.')
    say('  "이 자료로 2027년 사업 계획서를 한글 파일로 만들어 줘"')
    say('  "행사 안내문 한 쪽으로, 참가 신청서 붙여서"')
    say('  "이 보고서 hwpx 점검해 줘"')
    say('Claude Code는 새 대화부터, Codex·Gemini CLI는 다시 실행하면 스킬 목록(/skills)에 보입니다.')
    say('쪽을 아래까지 자동으로 채우려면 한 번만: bash tools/setup_renderer.sh (맥·리눅스, 크로미움을 받습니다)')


if __name__ == '__main__':
    main(sys.argv[1:])
