# Builds data/<char>.json for all five characters.
# Inputs (src/): official-luchen.json, official-xiaoyi.json (from each character's catalogue page),
#                bwiki.json (Bilibili wiki 周边图鉴, to 2023-08), bday-<key>.json (2024+ birthdays, optional)
import json, os, re, urllib.parse
R = os.path.dirname(os.path.abspath(__file__))
S = lambda f: f'{R}/src/{f}'
CH = {'luchen': '陆沉', 'xiaoyi': '萧逸', 'qi': '齐司礼', 'charlie': '查理苏', 'xia': '夏鸣星'}
ZH2K = {v: k for k, v in CH.items()}

# ---------- product types ----------
TYPES = [
    ('plush', '봉제 인형·쿠션', ['玩偶', '毛绒', '抱枕', '娃娃', '棉花', '蛋壳', '봉제', '인형']),
    ('badge', '캔뱃지', ['徽章', '뱃지', '马口铁']),
    ('stand', '아크릴 스탠드', ['立牌', '스탠드']),
    ('acrylic', '아크릴 오브제·액자', ['摆件', '装饰画', '麻将', '装饰框', '流沙', '砖', '咕卡', '오브제', '액자', '摇摇乐', '셰이커']),
    ('charm', '키링·참', ['挂链', '挂绳', '挂件', '吊牌', '挂饰', '钥匙扣', '키링', '护身符', '부적']),
    ('shikishi', '색지', ['色纸', '색지']),
    ('card', '카드·티켓', ['收藏卡', '相卡', '闪卡', '抽拉卡', '拍立得', '明信片', '镭射票', '收藏票', '纪念票', '卡组', '透卡', '小卡', '食玩卡', '卡册', '交通卡', '카드', '티켓']),
    ('poster', '포스터·족자', ['海报', '挂画', '포스터', '족자']),
    ('stationery', '문구·달력', ['邀请函', '贴纸', '书签', '书册', '台历', '月历', '文件夹', '鼠标垫', '书封', '手账', '板夹', '笔记', '다이어리', '달력', '스티커', '클립보드']),
    ('living', '생활용품·가방', ['数据线', '礼罐', '相框', '居家百货', '杯', '冰箱贴', '手机支架', '箱包', '包', '扇', '丝巾', '餐垫', '装饰盘', '帽子', '毛巾', '컵', '가방']),
    ('box', '기프트박스', ['礼盒', '礼包', '박스']),
    ('jewel', '액세서리', ['戒指', '饰品', '手链', '美甲贴', '项链', '吊坠', '发带', '发圈', '반지', '팔찌', '네일']),
    ('figure', '피규어', ['手办', '피규어']),
    ('food', '식음료 콜라보', ['芝士', '蛋糕', '糖型', '음료']),
    ('media', '음반·도서', ['黑胶', '美术集', '画集', 'LP']),
]
TYPE_NAME = {k: n for k, n, _ in TYPES}

def types_of(*texts):
    t = ' '.join(x for x in texts if x)
    t = t.replace('饭盒', '杯').replace('盲盒', '').replace('端盒', '').replace('도시락', '컵').replace('랜덤 박스', '')
    out = [k for k, _, kws in TYPES if any(w in t for w in kws)]
    # a box that holds badges etc. is still a box first
    return out or ['etc']

# ---------- official data ----------
def load(f, d=None):
    p = S(f)
    return json.load(open(p)) if os.path.exists(p) else d

off = {c: load(f'official-{c}.json', []) for c in ['luchen', 'xiaoyi']}
group_base = [x for x in off['luchen'] if x['kind'] == 'group']
SP = {}
exec(open(S('series_prices.py'), encoding='utf-8').read(), SP)
NW = {}
exec(open(S('new2026.py'), encoding='utf-8').read(), NW)
SP['P'].update(NW['NP']); SP['GP'].update(NW['NG'])
for k, v in NW['NS'].items():
    if v[5]: SP['CHARS'][k] = v[5]
NEW_GROUPS = [dict(id=k, kind='group', year=int(v[2][:4]), date=v[2], ko=v[1], zh=v[0], items='', price=None, priceTxt='미확인', early=None,
                   unit='', lim='y', limTxt=f'기간한정 예약 판매 ({v[3]})', re=[], shop='위챗 미니프로그램「光与夜之恋周边商城」· 谷乐屋 GOODSLOVE 매장 수령',
                   src=[[NW['XM'] + v[4], '공식 상품 공지 (샤오미 게임센터 게재본)']], img='', note='', thumb=f'img/series/{k}.webp')
              for k, v in NW['NS'].items()]
KN = {'luchen': '육시헌', 'xiaoyi': '소휘', 'qi': '제신율', 'charlie': '차이수', 'xia': '하민성'}

def expand(x, c):
    """Split an official group series into this character's own items (prices read from the announcement poster)."""
    sid = x['id']
    if sid in SP['CHARS'] and c not in SP['CHARS'][sid]: return []
    if sid not in SP['P']:
        if sid in SP['GP']:
            p, u, txt = SP['GP'][sid]
            x = dict(x, price=p, unit=u if p is not None else '', priceTxt='' if p is not None else '공통 도안 · 상세는 비고', note=(x.get('note') or '') + (' ' if x.get('note') else '') + '공지 가격: ' + txt)
        if sid in SP['CHARS']: x['chars'] = SP['CHARS'][sid]
        return [x]
    base = re.sub(r'系列$', '', x['zh'])
    out = []
    for n, (zh, ko, price, unit, *ear) in enumerate(SP['P'][sid], 1):
        zh2 = zh if zh.startswith(base) else base + ' ' + re.sub(r'^系列', '', zh)
        out.append(dict(x, id=f'{sid[2:]}-{n}', chars=[c], zh=zh2, ko=f'{x["ko"]} · {ko} ({KN[c]} 버전)',
                        items='', price=price, priceTxt='', unit=unit if unit != '~' else '', early=ear[0] if ear else None, alt='',
                        note='공지 포스터에서 가격 판독. ' + ('이미지는 포스터에서 이 캐릭터 버전만 잘라낸 것(포스터 배치 순서 기준)' if os.path.exists(f'{R}/img/items/{sid[2:]}-{n}_{c}.webp') else '이미지는 포스터의 해당 품목 부분(5인 전체)' if os.path.exists(f'{R}/img/items/{sid[2:]}-{n}_all.webp') else '캐릭터별 개별 이미지는 포스터 참고'), thumb=next((p for p in [f'img/items/{sid[2:]}-{n}_{c}.webp', f'img/items/{sid[2:]}-{n}_all.webp', x.get('thumb') or '', f'img/series/{sid}.webp'] if p and os.path.exists(f'{R}/{p}')), ''),
                        types=types_of(zh, ko)))
    return out
G = {x['id']: x for x in group_base}

# wiki series prefix -> official group id
SER = {'日之将蚀系列': 's-ri', '逐影流光系列': 's-zy', '第二弹': 's-tf2', '第三弹': 's-tf3', '尘封的雪影': 's-xy',
       '慕心之匙': 's-mx', '慕心之匙礼盒': 's-mx', '日日夜夜系列': 's-rr', '月升怪谈系列': 's-ys', '悠游夏日': 's-yy',
       '爱意微醺香槟杯礼盒': 's-xb', '繁花与序章系列': 's-fh', '长梦烬余痕系列': 's-cm', '欲海狂澜系列': 's-yh',
       '2023台历': 's-cal23', '桂时与你系列': 's-gs', '情热至深系列': 's-qr', '闺月私语系列': 's-gy',
       '情热24小时系列': 's-qr24', '寂静撞击2624系列': 's-jj', '浮梦夏日长系列': 's-fm', '2022双十一系列': 's-ss11'}
BV = {'直至燃为灰烬': 's-bv9', '听不见的呼救': 's-bv11', '失败者的失败': 's-bv13', '太阳为谁而升': 's-bv15', '由于感到了爱': 's-bvlove', '大雪化为乌有': 's-bv2a'}

ITEM_KO = [('Q版马口铁徽章', 'SD 캔뱃지'), ('马口铁徽章', '캔뱃지'), ('方形徽章', '사각 캔뱃지'), ('椭圆徽章', '타원 캔뱃지'), ('徽章', '캔뱃지'),
           ('Q版亚克力立牌', 'SD 아크릴 스탠드'), ('Q版立牌', 'SD 아크릴 스탠드'), ('亚克力立牌', '아크릴 스탠드'), ('立牌', '아크릴 스탠드'),
           ('色纸', '색지'), ('收藏卡', '컬렉션 카드'), ('相卡', '포토카드'), ('闪卡', '홀로 카드'), ('抽拉卡', '슬라이드 카드'),
           ('镭射票', '레이저 티켓'), ('收藏票', '컬렉션 티켓'), ('纪念票', '기념 티켓'), ('礼盒', '기프트박스'), ('PVC海报', 'PVC 포스터'), ('海报', '포스터'),
           ('挂画', '족자'), ('装饰画', '아크릴 액자'), ('摆件', '오브제'), ('毛绒挂件', '봉제 키링'), ('挂件', '키링'), ('吊牌', '태그'),
           ('玩偶', '인형'), ('抱枕', '쿠션'), ('鼠标垫', '마우스패드'), ('文件夹', '파일'), ('台历', '탁상달력'), ('月历', '월력'),
           ('杯垫', '코스터'), ('冰箱贴', '냉장고 자석'), ('贴纸', '스티커'), ('书签', '책갈피'), ('卡套', '카드 홀더'), ('手机支架', '휴대폰 거치대'),
           ('明信片', '엽서'), ('一段', ' 1단'), ('二段', ' 2단'), ('套组', ' 세트'), ('限定', ' 한정'), ('生日', '생일 '), ('随机', '랜덤 '),
           ('立绘', '일러스트 '), ('签绘', '사인 '), ('纪念', '기념 '), ('首饰架', '액세서리 거치대'), ('美甲贴', '네일 스티커'), ('杯子', '컵'), ('马克杯', '머그컵')]

KO = json.load(open(S('ko_terms.json')))

def ko_item(z):
    s = z
    for a, b in ITEM_KO: s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip()

def wiki_date(r):
    m = re.search(r'首发：?(\d{4})年(\d{1,2})月', r['note'])
    if m: return f'{m.group(1)}-{int(m.group(2)):02d}'
    m = re.search(r'(\d{4})年(\d{1,2})月', r['note'])
    if m: return f'{m.group(1)}-{int(m.group(2)):02d}'
    m = re.match(r'(20\d\d)', r['t']) or re.search(r'联动(20\d\d)', r['note']) or re.search(r'(20\d\d)', r['ser'] or '')
    return m.group(1) if m else ''

def wiki_items():
    rows = json.load(open(S('bwiki.json')))
    out = []
    for i, r in enumerate(rows):
        chars = [ZH2K[c.strip()] for c in re.split('[、,，]', r['ch']) if c.strip() in ZH2K]
        if not chars: chars = list(CH)  # 其他 -> shown for everyone
        parts = r['t'].split('·')
        pre = parts[0]
        gid = SER.get(pre)
        if pre in ('光夜变奏系列', '光夜变奏-新生乐章系列') and len(parts) > 1: gid = BV.get(parts[1])
        g = G.get(gid) if gid else None
        src_s = r['src']; note = r['note']
        if '生日' in r['t'] and len(chars) == 1: kind = 'solo'
        elif '线下' in src_s or '联动' in note or '联动' in src_s: kind = 'collab'
        else: kind = 'group' if len(chars) == 1 and g is not None else ('group' if src_s == '网店' else 'collab')
        p = r['p'].strip(); price = None; unit = ''; ptxt = ''
        m = re.match(r'^(\d+(?:\.\d+)?)(元)?(/.*)?$', p)
        if m: price = float(m.group(1)); price = int(price) if price.is_integer() else price; unit = (m.group(3) or '').replace('抽', '회')
        else: ptxt = {'满赠': '구매 특전 (비매품)', '获赠': '증정 (비매품)'}.get(p, p or '미확인')
        em = re.search(r'优惠价(\d+)', note)
        lim = 'y' if ('限时' in note or kind == 'collab' or kind == 'solo') else ('n' if '常驻' in note else 'u')
        date = (g['date'] if g and g['date'] else wiki_date(r))
        title_wo_char = '·'.join(x for x in parts if x not in CH.values()) or r['t']
        segs = [x for x in parts if x not in CH.values()]
        ko = ' · '.join(KO.get(x, ko_item(x)) for x in segs)
        shop = {'网店': '天猫「光与夜之恋旗舰店」· 聚诚品「光与夜之恋周边商城」'}.get(src_s, '오프라인 행사·매장' if src_s == '线下' else '오프라인 행사 + 콜라보 온라인샵')
        src = [[f'https://wiki.biligame.com/qqlove/{urllib.parse.quote(r["t"])}', '비리비리 위키 周边图鉴 (팬 위키)']]
        if g: src = g['src'] + src
        it = dict(id=f'w{i}', kind=kind, chars=chars, year=int(date[:4]) if date else None, date=date, ko=ko.strip(' ·'), zh=r['t'],
                  price=price, priceTxt=ptxt if price is None else '', unit=unit, early=int(em.group(1)) if em else None,
                  lim=lim, limTxt=(g['limTxt'] if g else ('상시 판매' if lim == 'n' else '기간 한정' if lim == 'y' else '')),
                  re=(g['re'] if g else []), shop=shop, src=src, img=r['im'][0][3] if r['im'] and len(r['im'][0]) > 3 else '',
                  noteZh=re.sub(r'<br\s*/?>', ' · ', note), wiki=1, gid=gid or '',
                  types=types_of(r['ty'], r['t']), thumb=f'img/wiki/w{i}.webp' if os.path.exists(f'{R}/img/wiki/w{i}.webp') else '')
        out.append(it)
    return out

CB = {}
exec(open(S('collab.py'), encoding='utf-8').read(), CB)

def collab_items(c):
    """Collab / pop-up goods (src/collab.py), one entry per item per character.
    item = (zh, ko, price, unit[, url | {url, priceTxt, note}]); group skip={char: [n,...]} drops items already listed elsewhere."""
    out = []
    for cid, g in CB['COL'].items():
        if g.get('chars') and c not in g['chars']: continue
        n = 0
        for gzh, gko, its in (g.get('groups') or [('', '', g['items'])]):
            for it in its:
                n += 1
                zh, ko, price, unit = it[:4]
                iid = f'{cid}-{n}'
                if n in (g.get('skip') or {}).get(c, []): continue
                opt = it[4] if len(it) > 4 and isinstance(it[4], dict) else {}
                url = it[4] if len(it) > 4 and isinstance(it[4], str) else opt.get('url')
                own = os.path.exists(f'{R}/img/items/{iid}_{c}.webp')
                thumb = f'img/items/{iid}_{c}.webp' if own else (f'img/items/{iid}_all.webp' if os.path.exists(f'{R}/img/items/{iid}_all.webp') else '')
                src = ([[url, '품목 공지 (웨이보)']] if url else []) + g['src']
                gnote = g['note'] if own or 'sr2' != cid else g['note'].replace('캐릭터별 상품 사진', '전체 상품 사진')
                dt = opt.get('date', g['date'])
                out.append(dict(id=iid, kind='collab', chars=[c], year=int(dt[:4]), date=dt,
                                ko=f"{g['ko']} · {gko + ' ' if gko else ''}{ko} ({KN[c]} 버전)",
                                zh=f"{g['zh']} · {gzh + ' ' if gzh else ''}{zh}", items='', price=price,
                                priceTxt=opt.get('priceTxt', '' if price is not None else '미확인'), unit=unit,
                                early=None, alt=opt.get('alt', ''), lim='y', limTxt=g['lim'], re=[], shop=g['shop'], src=src, img='',
                                note=(opt['note'] + ' ' if opt.get('note') else '') + gnote,
                                types=types_of(zh, ko), thumb=thumb))
    return out

JT = dict(date='2024-01-28', year=2024, lim='y', limTxt='기간한정 예약 (2024-01-28 ~ 02-28)',
          shop='天猫「光与夜之恋旗舰店」· 聚诚品「光与夜之恋周边商城」', re=[],
          src=[['https://www.taptap.cn/moment/499960777503933235', '공식 상품 공지']])

def build(c):
    items = []
    wk = [x for x in wiki_items() if c in x['chars']]
    official = off.get(c)
    if official is None:  # new characters: shared group list + their own birthday file
        official = [dict(x) for x in group_base] + load(f'bday-{c}.json', [])
    official = official + [dict(x) for x in NEW_GROUPS]
    covered = {x['gid'] for x in wk if x['gid'] and x['chars'] == [c]}
    for x in official:
        x = dict(x)
        if x['id'] == 's-jt': continue
        if x['kind'] == 'group' and x['id'] in covered: continue
        x.setdefault('chars', [c] if x['kind'] == 'solo' else (list(CH) if x['kind'] == 'group' else [c]))
        x['types'] = types_of(x.get('zh'), x.get('ko'), x.get('items'))
        if x.get('thumb') and not x['thumb'].startswith('img/'): x['thumb'] = f'img/{c}/{x["thumb"]}.webp'
        items.extend(expand(x, c) if x['kind'] == 'group' else [x])
    have_bday = {x['year'] for x in items if x['kind'] == 'solo' and x.get('year')}
    gifts = {x['year'] for x in items if x['id'].startswith('g')}
    for x in wk:
        if x['kind'] == 'solo' and re.match(r'20\d\d生日系列', x['zh']) and x['year'] in have_bday and c in off: continue
        if '生日限定相卡' in x['zh'] and x['year'] in gifts: continue
        items.append(x)
    items.append(dict(id='jt-plush', kind='collab', chars=[c], ko='「동심」 상하이 교통카드 콜라보 봉제 인형 (교통카드 칩 내장)', zh=f'萌动童心联名毛绒交通卡·{CH[c]}款',
                      price=98, priceTxt='', unit='', early=None, types=['plush', 'card'], thumb=f'img/{c}/jt-plush.webp', img='', **JT))
    items.append(dict(id='jt-card', kind='collab', chars=[c], ko='「동심」 상하이·시안·광저우 교통카드 (카드형)', zh=f'萌动童心联名交通卡·{CH[c]}款',
                      price=40, priceTxt='', unit='', early=None, types=['card'], thumb='img/series/s-jt.webp', img='', **JT))
    items.extend(collab_items(c))
    for x in items:
        sid = x['id'] if x['id'].startswith('s-') else 's-' + x['id'].rsplit('-', 1)[0]
        for d, aid in NW['RR'].get(sid, []):
            r = [d, NW['XM'] + aid, '여분 재판매(余量返场)']
            if r not in x.setdefault('re', []): x['re'] = x['re'] + [r]
        if x.get('thumb') and not os.path.exists(f'{R}/{x["thumb"]}'): x['thumb'] = ''
        if not x.get('thumb'):
            for p in [f'img/{c}/{x["id"]}.webp', f'img/series/{x["id"]}.webp']:
                if os.path.exists(f'{R}/{p}'): x['thumb'] = p; break
            else: x['thumb'] = ''
        x.setdefault('re', []); x.setdefault('src', [])
    json.dump(items, open(f'{R}/data/{c}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    return items

if __name__ == '__main__':
    json.dump([[k, n] for k, n, _ in TYPES] + [['etc', '기타']], open(f'{R}/data/types.json', 'w'), ensure_ascii=False)
    for c in CH:
        it = build(c)
        print(c, len(it), 'thumbs', sum(1 for x in it if x['thumb']), 'priced', sum(1 for x in it if x.get('price') is not None))
