# -*- coding: utf-8 -*-
"""렌더러(rhwp) 준비를 파이썬만으로 한다. 윈도에서 쓴다(맥·리눅스는 setup_renderer.sh와 같은 일).

    python tools/setup_renderer.py          (윈도에서 python이 없으면 py -3 tools/setup_renderer.py)

하는 일
  1) @rhwp/core(MIT)의 rhwp.js, rhwp_bg.wasm, LICENSE를 npm 저장소에서 받아 무결성을 확인하고 tools/rhwp_www/에 넣는다(npm이 없어도 된다).
  2) 쪽 그림용 화면 글꼴 Pretendard(SIL OFL 1.1)를 받는다. 받지 못해도 돈다.
  3) 파이썬 꾸러미 playwright를 깔고 chromium을 받는다(환경 변수 CHROME에 크롬이 있으면 chromium은 건너뜀).
  4) 견본 하나를 그려 쪽수가 나오는지 본다. 그리지 못하면 받은 rhwp 파일을 지워 렌더러가 '없음'으로 보이게 한다.
     반쯤 된 상태(파일은 있는데 그리지 못함)를 남기지 않아, 그때는 쪽 높이 어림으로 만든다.

GOSU_RENDER_CMD(다른 쪽 그리기 명령)가 있으면 아무것도 하지 않는다. 그 값이 있으면 쪽 그림은 늘 그 명령으로 그린다."""
import base64, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request
import utf8io; utf8io.stdio()      # 윈도 기본 코드 페이지(cp949)에서도 한글 출력이 깨지지 않게

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WWW = os.path.join(HERE, 'rhwp_www')
REG = 'https://registry.npmjs.org/'
RHWP_FILES = ('rhwp.js', 'rhwp_bg.wasm')


def say(s):
    print(s, flush=True)      # 윈도에서 불러낸 프로그램(pip, playwright)의 출력과 차례가 섞이지 않게


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'hangeul-gosu-setup'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def pick(meta, major, minor, least):
    """^major.minor.least에 맞는 가장 높은 판(정식 판만)."""
    best = None
    for v in meta.get('versions', {}):
        m = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)', v)
        if m and int(m.group(1)) == major and int(m.group(2)) == minor and int(m.group(3)) >= least:
            if best is None or int(m.group(3)) > int(best.split('.')[2]):
                best = v
    return best


def tarball(meta, ver):
    """npm 묶음을 받아 저장소가 적어 둔 무결성 값(sha512, 없으면 sha1)과 맞춰 본다."""
    dist = meta['versions'][ver]['dist']
    data = get(dist['tarball'])
    integ = dist.get('integrity', '')
    if integ.startswith('sha512-'):
        ok = base64.b64encode(hashlib.sha512(data).digest()).decode() == integ[7:]
    else:
        ok = hashlib.sha1(data).hexdigest() == dist.get('shasum', '')
    if not ok:
        raise ValueError(f'{dist["tarball"]}의 무결성 값이 맞지 않습니다')
    return tarfile.open(fileobj=io.BytesIO(data), mode='r:gz')


def put(tf, member, dest):
    """묶음 안의 파일 하나만 꺼내 정한 자리에 쓴다(경로를 묶음에서 받지 않는다)."""
    f = tf.extractfile(member)
    if f is None:
        raise KeyError(member)
    tmp = dest + '.part'
    with open(tmp, 'wb') as o:
        shutil.copyfileobj(f, o)
    os.replace(tmp, dest)


def pip_playwright():
    base = [sys.executable, '-m', 'pip', 'install', '--quiet', 'playwright']
    for extra in ([], ['--user'] if os.name == 'nt' else ['--break-system-packages']):
        if subprocess.run(base + extra).returncode == 0:
            return True
    return False


def verify():
    """견본 설계서 하나를 임시 폴더에 만들고 그려 본다. 성공하면 쪽수, 아니면 None과 까닭."""
    d = tempfile.mkdtemp(prefix='gosu-setup-')
    try:
        out = os.path.join(d, 'check.hwpx')
        r = utf8io.run([sys.executable, os.path.join(HERE, 'build.py'), os.path.join(ROOT, 'samples', 'spec_letter.json'), out])
        if not os.path.exists(out):
            return None, '견본을 만들지 못함: ' + (r.stdout + r.stderr).strip()[-300:]
        r = utf8io.run([sys.executable, os.path.join(HERE, 'render.py'), out, os.path.join(d, 'r')], env=utf8io.env_for(dict(os.environ, RHWP_PORT='8799')))
        m = re.search(r'pages (\d+)', r.stdout)
        return (int(m.group(1)), '') if m and int(m.group(1)) > 0 else (None, (r.stdout + r.stderr).strip()[-600:])
    finally:
        shutil.rmtree(d, ignore_errors=True)
        try:
            os.remove(os.path.join(WWW, 'doc-8799.hwpx'))
        except OSError:
            pass


def main():
    if os.environ.get('GOSU_RENDER_CMD'):
        say('GOSU_RENDER_CMD가 있어 준비하지 않습니다. 쪽 그림은 그 명령으로 그립니다(refs/external-tools.md).')
        return 0
    os.makedirs(WWW, exist_ok=True)
    say('[1/4] @rhwp/core 내려받기')
    try:
        meta = json.loads(get(REG + '@rhwp%2Fcore'))
        ver = pick(meta, 0, 9, 1)
        if not ver:
            raise ValueError('맞는 판(0.9.1 이상 0.9.x)이 없습니다')
        with tarball(meta, ver) as tf:
            for f in RHWP_FILES:
                put(tf, 'package/' + f, os.path.join(WWW, f))
            try:
                put(tf, 'package/LICENSE', os.path.join(WWW, 'RHWP_LICENSE'))
            except KeyError:
                pass
        say(f'  @rhwp/core {ver}')
    except Exception as e:
        say(f'  받지 못했습니다({e.__class__.__name__}: {e}). 인터넷 연결을 확인하세요. 렌더러 없이 쪽 높이를 어림해 만들고, 쪽 끝은 한글에서 확인합니다.')
        return 1
    say('[2/4] 쪽 그림용 화면 글꼴 Pretendard(받지 못해도 돈다)')
    try:
        meta = json.loads(get(REG + 'pretendard'))
        with tarball(meta, '1.3.9') as tf:
            for w in ('Light', 'Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold'):
                put(tf, f'package/dist/web/static/woff2/Pretendard-{w}.woff2', os.path.join(WWW, f'pret-{w}.woff2'))
            for lic in ('package/dist/LICENSE.txt', 'package/LICENSE.txt'):
                try:
                    put(tf, lic, os.path.join(WWW, 'PRETENDARD_LICENSE.txt'))
                    break
                except KeyError:
                    continue
    except Exception as e:
        say(f'  받지 못함(없어도 돈다): {e.__class__.__name__}')
    say('[3/4] 파이썬 꾸러미 playwright와 chromium')
    if not pip_playwright():
        say('  playwright를 깔지 못했습니다.')
    elif os.environ.get('CHROME'):
        say('  크롬(CHROME)이 있어 chromium은 건너뜀')
    elif subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium']).returncode != 0:
        say('  chromium을 받지 못했습니다.')
    say('[4/4] 견본을 그려 확인')
    n, why = verify()
    if n:
        say(f'끝. 렌더러가 견본을 {n}쪽으로 그렸습니다. 이제 쪽을 재서 아래까지 채웁니다.')
        return 0
    for f in RHWP_FILES:      # 반쯤 된 상태를 남기지 않는다: 렌더러가 '없음'으로 보이게
        try:
            os.remove(os.path.join(WWW, f))
        except OSError:
            pass
    say('렌더러로 쪽을 그리지 못해 받은 rhwp 파일을 지웠습니다. 렌더러 없이 쪽 높이를 어림해 만들고, 쪽 끝은 한글에서 확인합니다.')
    if why:
        say('  까닭: ' + why)
    return 1


if __name__ == '__main__':
    sys.exit(main())
