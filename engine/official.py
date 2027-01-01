# -*- coding: utf-8 -*-
"""기안문(공문) 부품: 두문(기관명·수신·(경유)·제목) → 본문(1. 가. 1) 항목, 붙임, 끝.) → 결문(발신 명의, 결재 줄, 협조자, 시행·접수, 주소·연락처, 공개 구분).

「행정업무의 운영 및 혁신에 관한 규정 시행규칙」 별지 제1호서식(기안문)의 짜임이다. 프리셋 'official'(여백 위 30·아래 15·왼쪽 20·오른쪽 15mm, 검정 글자)과 함께 쓴다.
항목 기호, '붙임', '끝.'은 부품이 붙인다. 받지 않은 값(결재자 이름, 문서 번호, 주소, 공개 구분)은 빨간 ○로 남긴다. 표기 규칙은 rules/official-doc.md.
"""
from hwpx import Cell

_GA = '가나다라마바사아자차카타파하'
_MARK = {1: lambda i: f'{i}.', 2: lambda i: _GA[i - 1] + '.', 3: lambda i: f'{i})', 4: lambda i: _GA[i - 1] + ')'}
_RED = lambda t: '{c:C00000:' + t + '}'


class Official:
    def _op(self, text, size=None, align='LEFT', left=0.0, indent=0.0, prev=0.0, nxt=0.0, font=None, tab=0, line=160, color='#000000', keep_next=False):
        d = self.D
        if self._top():
            prev = 0.0
        # 공문은 글자 크기와 줄 간격을 쪽 채움에 맞춰 바꾸지 않는다(_fixed). 남는 높이는 official_end의 늘림 자리가 받아 결문이 쪽 아래로 간다
        self._fixed(lambda: self.add(d.p(text, pp=d.pp(align=align, line=line, left=left, indent=indent, prev=prev, nxt=nxt, tab=tab, keep_word=True, keep_next=keep_next),
                                         size=size or self.Z['body'], color=color, font=font or self.F['body'])))

    def _orule(self, w=0.4, color='#000000', prev=0.0, nxt=0.0):
        d = self.D
        t = d.table([self.W], [[Cell('', bfid=d.bf(t=('SOLID', w, color)), margin=(0, 0, 0, 0))]], heights=[0.6], grid=False)
        self._obj(t, prev=prev, nxt=nxt, keep_next=True)

    def official_head(self, org, title, to='내부결재', via=''):
        """기안문 두문: 기관명, 수신, (경유), 제목, 가는 선. to: 받는 기관의 장(처리할 보조 기관). 기관 안에서 결재만 받는 문서는 '내부결재'."""
        self._doc_title = getattr(self, '_doc_title', '') or str(title)
        if self._cur_page is None and self._n_added == 0:
            self.page(1)      # 쪽 채움이 결문을 쪽 아래로 밀 수 있게
        org = str(org).strip()
        wide = ' '.join(org) if ' ' not in org and '{' not in org and len(org) <= 9 else org      # 짧은 기관명은 글자 사이를 띄운다
        self._op(wide, size=22.0, align='CENTER', font=self.F['display'], nxt=7.0, line=130)
        self._official_to = str(to)
        self._op('수신  ' + str(to))
        self._op('(경유)' + ('  ' + str(via) if via else ''))
        self._op('제목  ' + str(title))
        self._orule(prev=1.2, nxt=3.6)

    def official_body(self, items, attach=(), end=True):
        """기안문 본문. items = ['관련: …', ['다음과 같이 운영하고자 합니다.', ['일시: …', '장소: …']], {'table': {'header': […], 'rows': [[…]]}}].
        1. → 가. → 1) → 가) 기호는 단계에 맞춰 붙인다(손으로 적지 않는다). 항목이 하나뿐인 단계에는 기호를 붙이지 않고, 아래 항목이 그 단계의 기호를 쓴다.
        attach: 붙임 이름과 수량(['운영 계획서 1부.']). 둘 이상이면 번호를 붙인다. end: 맨 끝에 '끝.'을 단다."""
        em = self.Z['body'] * 0.3528      # 한 글자 너비(mm): 편람의 '2타'
        rows = []      # ('p', 단계, 기호, 글) | ('t', 표 인자)

        def split(x):
            if isinstance(x, (list, tuple)):
                if not x or not isinstance(x[0], str) or len(x) > 2 or (len(x) == 2 and not isinstance(x[1], (list, tuple))):
                    raise ValueError(f"항목은 '글'이나 ['글', [아래 항목…]] 꼴입니다: {x!r}")
                return x[0], (x[1] if len(x) == 2 else [])
            return str(x), []

        def walk(group, lv):
            texts = [x for x in group if not isinstance(x, dict)]
            marked, i = len(texts) > 1, 0
            if marked and lv > 4:
                raise ValueError('항목은 네 단계(1. 가. 1) 가))까지 씁니다')
            if marked and lv in (2, 4) and len(texts) > len(_GA):
                raise ValueError(f'가나다 항목은 {len(_GA)}개까지입니다. 표로 옮기거나 묶으세요')
            for x in group:
                if isinstance(x, dict):
                    if set(x) != {'table'}:
                        raise ValueError(f"본문의 {{…}}는 {{'table': {{'header': […], 'rows': […]}}}}만 됩니다: {list(x)}")
                    rows.append(('t', x['table'])); continue
                text, kids = split(x)
                i += 1
                rows.append(('p', lv, _MARK[lv](i) if marked else '', text))
                if kids:
                    walk(kids, lv + 1 if marked else lv)

        walk(items, 1)
        attach = [attach] if isinstance(attach, str) else list(attach or [])
        fin = '  끝.' if end else ''
        for k, r in enumerate(rows):
            last = k == len(rows) - 1 and not attach
            if r[0] == 't':
                kw = dict(r[1])
                kw.setdefault('cols', None)
                kw.setdefault('label_col', False)
                self.table(kw.pop('cols'), kw.pop('header'), kw.pop('rows'), **kw)
                if last and fin:
                    self._op(fin)      # 본문이 표로 끝나면 표 아래 왼쪽에서 두 칸 띄운다
                continue
            _, lv, mark, text = r
            start = em * (lv - 1)
            body = start + em * ({1: 1.32}.get(lv, 1.78) if mark else 0.0)
            self._op((mark + '⇥' if mark else '') + text + (fin if last else ''), left=body, indent=-(body - start), tab=1 if mark else 0)
        # 본문 높이 어림(mm): 두 쪽이 넘는 문서는 official_end가 쪽 채움을 끈다
        lh = self.Z['body'] * 0.3528 * 1.6
        self._official_h = getattr(self, '_official_h', 0.0) + lh * len(attach) + sum(
            7.0 * (len(r[1].get('rows') or []) + 1) if r[0] == 't' else lh * max(1, -(-len(r[3]) * 0.8 * em // (self.W - em * (r[1] + 0.8)))) for r in rows)
        lab = em * 3.0      # '붙임' + 두 칸
        num = em * 1.32 if len(attach) > 1 else 0.0
        for i, a in enumerate(attach):
            a = str(a).strip()
            a += '' if a.endswith('.') else '.'
            n = f'{i + 1}. ' if len(attach) > 1 else ''
            self._op(('붙임⇥' if i == 0 else '⇥') + n + a + (fin if i == len(attach) - 1 else ''), left=lab, indent=-lab, tab=1, prev=4.0 if i == 0 else 0.0)

    def official_end(self, approval=('기안자', '결재자'), sender='', coop='', number='', received='', zip_code='', address='', homepage='', phone='', fax='', email='', disclosure='', recipients=()):
        """기안문 결문: 발신 명의, 굵은 회색 선, 결재 줄, 협조자, 시행·접수, 주소·연락처, 공개 구분. 쪽 아래로 민다(표가 아니라 줄 글).
        approval: 기안자부터 결재권자까지 ['교사', ['교감', '홍길동']]. 이름이 없으면 빨간 ○○○. sender: 발신 명의('한글초등학교장'). 내부결재 문서는 비운다.
        recipients: 받는 곳이 여럿이라 수신을 '수신자 참조'로 적었을 때 발신 명의 아래 '수신자' 줄에 적을 이름들(['가람초등학교장', '나래초등학교장']).
        number: 처리과명-일련번호와 시행일('교무부-1234(2026. 10. 2.)'). disclosure: '대국민공개', '부분공개(6호)', '비공개'. 받지 않은 값은 비워 두면 빨간 ○로 남는다."""
        if sender:
            self.gap(12.0)
            s = str(sender).strip()
            self._op(' '.join(s) if ' ' not in s and '{' not in s and len(s) <= 11 else s, size=20.0, align='CENTER', font=self.F['display'], line=130, keep_next=True)
        rcv = [recipients] if isinstance(recipients, str) else list(recipients or [])
        if rcv or '수신자 참조' in getattr(self, '_official_to', ''):
            lab = self.Z['body'] * 0.3528 * 4.0      # '수신자' + 두 칸
            self._op('수신자⇥' + (', '.join(str(r) for r in rcv) or _RED('○○○')), left=lab, indent=-lab, tab=1, prev=4.0, keep_next=True)
        page_h = 297.0 - sum((self.margins or (20, 20))[:2])
        if getattr(self, '_official_h', 0.0) + 55.0 + 40.0 + (22.0 if sender else 0.0) + (10.0 if rcv else 0.0) > page_h * 1.05:
            self.marks.clear()      # 한 쪽에 들지 않는다: 글자·줄 간격이 그대로라 쪽 채움이 줄일 것이 없으므로 결문은 본문 바로 아래에 둔다
        self.flex(35.0, base=8.0)      # 무게가 커서 쪽 채움 한 번에 쪽 아래까지 밀린다
        self._orule(w=1.5, color='#A6A6A6', nxt=1.2)
        val = lambda v, hole: str(v) if v else _RED(hole)

        def who(x):
            role, name = (x[0], x[1] if len(x) > 1 else '') if isinstance(x, (list, tuple)) else (x, '')
            return f'{role} ' + val(name, '○○○')

        P = lambda t, last=False: self._op(t, size=10.0, line=150, keep_next=not last)
        P('        '.join(who(x) for x in approval))
        P('협조자' + ('  ' + str(coop) if coop else ''))
        P('시행  ' + (str(number) if number else _RED('처리과명-○○○○') + '(' + _RED('○○○○. ○○. ○○.') + ')') + '        접수' + ('  ' + str(received) if received else ''))
        P('우 ' + val(zip_code, '○○○○○') + '  ' + val(address, '도로명 주소') + '  / ' + val(homepage, '누리집 주소'))
        P('전화 ' + val(phone, '○○○-○○○-○○○○') + '  전송 ' + val(fax, '○○○-○○○-○○○○') + '  / ' + val(email, '전자우편 주소') + '  / ' + val(disclosure, '공개 구분'), last=True)
