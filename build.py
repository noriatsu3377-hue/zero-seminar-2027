#!/usr/bin/env python3
"""data/seminars.json からトップページと各セミナー詳細ページを生成する。

使い方:  python3 build.py
日程・受講条件などは data/seminars.json だけを編集すれば、全ページに反映される。
詳細ページは seminars/<slug>/index.html に出力するので、GitHub Pages で
/seminars/<slug>/ に直接アクセス・再読み込みしても 404 にならない。
"""
import json
import html
import os
import hashlib
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(ROOT, 'data', 'seminars.json'), encoding='utf-8'))
SITE, INS, SEMS = DATA['site'], DATA['instructor'], DATA['seminars']
BY = {s['slug']: s for s in SEMS}
RELEASE_OF = {slug: r for r in SITE['release'] for slug in r['slugs']}
E = html.escape
ASSET_VERSIONS = {name: hashlib.sha256(open(os.path.join(ROOT, "assets", name), "rb").read()).hexdigest()[:12] for name in ("style.css", "main.js")}


STATUS_LABEL = {'before': '受付前', 'open': '受付中', 'full': '満席', 'closed': '受付終了', 'finished': '開催終了'}
OUTLINE_ROWS = [('time', '時間'), ('venue', '会場・アクセス'), ('price', '受講料'), ('capacity', '定員'), ('items', '持ち物・服装'),
                ('deadline', '申込期限'), ('payment', '支払い方法'), ('cancel', 'キャンセル条件')]
PENDING_TXT = '受付開始時にご案内します'


def status(s):
    st = s.get('status', 'before')
    if st == 'before':
        return f"受付前（{RELEASE_OF[s['slug']]['month']}受付開始予定）"
    return STATUS_LABEL[st]


def can_apply(s):
    # 受付中かつ正式な申込URLがある場合のみ「申し込む」を出す。受付開始月から自動で受付中にはしない。
    return s.get('status') == 'open' and bool(s.get('apply_url'))


def line_button(base, label='公式LINEで受付案内を受け取る', cls='btn solid'):
    if SITE['line_url']:
        return f'<a class="{cls}" href="{E(SITE["line_url"])}" rel="noopener">{label}</a>'
    return f'<span class="btn disabled" aria-disabled="true">{label}<small style="font-size:.75em">（準備中）</small></span>'


def cta(s, base, cls='btn solid', short=False):
    if can_apply(s):
        label = 'この講座に申し込む' if short else f'{E(s["name"])}に申し込む'
        return f'<a class="{cls}" href="{E(s["apply_url"])}" rel="noopener">{label}</a>'
    st = s.get('status', 'before')
    label = {'full': '公式LINEで次回の案内を受け取る', 'closed': '公式LINEで次回の案内を受け取る',
             'finished': '公式LINEで次回の案内を受け取る'}.get(st, '公式LINEで受付案内を受け取る')
    return line_button(base, label, cls)


def members_box(base, full=True):
    """ZERO MEMBERS 有料会員特典（2027年）。料金表や会員価格の金額は載せない。"""
    if not full:
        return (f'<p class="members-note"><strong>ZERO MEMBERS 有料会員特典：</strong>有料会員は、2027年の対象セミナーを通常受講料の15％OFFで受講いただけます。'
                f'割引対象外のお申し込みは通常価格です。<a href="{base}#members">会員特典について</a></p>')
    return f'''<div id="members" class="members fade">
  <p class="eyebrow">MEMBERS</p>
  <h3>ZERO MEMBERS 有料会員特典</h3>
  <div class="members-compare" role="list">
    <div class="mc" role="listitem"><span class="mc-who">一般の方</span><span class="mc-what">通常受講料</span></div>
    <div class="mc mc-member" role="listitem"><span class="mc-who">ZERO MEMBERS 有料会員</span><span class="mc-what">通常受講料の15％OFF</span></div>
  </div>
  <p>ZERO MEMBERSの有料会員は、2027年の対象セミナーを通常受講料の15％OFFで受講いただけます。継続して学ぶ皆さまの、現場での実践と技術の習得を応援します。</p>
  <p><strong>割引のほかに、会員になると</strong></p>
  <ul class="members-list">
    <li>会員限定の講義（107本以上・毎月追加／音声でも聴けます）</li>
    <li>毎月のZoom勉強会と症例相談（アーカイブあり）</li>
    <li>会員限定オープンチャットで講師に直接質問・相談</li>
  </ul>
  <p class="members-price">月額4,980円（税込）</p>
  <p><a class="btn" href="https://noriatsu3377-hue.github.io/ZERO-/members.html" rel="noopener">ZERO MEMBERSについて詳しく見る</a></p>
  <p class="members-sub">割引対象外のお申し込みは通常価格でのご案内となります。早期申込割引はありません。各講座の受講料・定員は、受付開始時にご案内します。<br>※無料の公式LINE登録や無料コミュニティへの参加は、有料会員割引の対象ではありません。</p>
</div>'''


def ov(s, key):
    v = (s.get('outline') or {}).get(key, '')
    return E(v) if v else PENDING_TXT


def head(title, desc, base):
    return f'''<!DOCTYPE html>
<html lang="ja" class="no-js">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:type" content="website">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;500&family=Noto+Sans+JP:wght@400;500&family=Noto+Serif+JP:wght@500&display=swap">
<link rel="stylesheet" href="{base}assets/style.css?v={ASSET_VERSIONS["style.css"]}">
<script src="{base}assets/main.js?v={ASSET_VERSIONS["main.js"]}" defer></script>
</head>
<body class="has-sticky">
<a class="skip" href="#main">本文へ移動</a>
<header class="site-header"><div class="wrap">
  <a class="brand" href="{base}">ZERO<small>ZERO式 2027 年間セミナー</small></a>
  <nav class="nav" aria-label="サイト内">
    <a href="{base}#schedule">年間スケジュール</a><a href="{base}#instructor">講師</a><a href="{base}#seminars">セミナー一覧</a><a href="{base}#entry">受付・申込</a>
  </nav>
  <details class="mobile-menu"><summary>メニュー</summary><nav aria-label="スマートフォンのサイト内メニュー"><a href="{base}#schedule">年間スケジュール</a><a href="{base}#instructor">講師プロフィール</a><a href="{base}#seminars">セミナー一覧</a><a href="{base}#entry">受付・申込</a></nav></details>
</div></header>
'''


def foot(base, sticky):
    return f'''<footer class="site-footer">
  <p><a href="{base}">トップページ</a> ／ <a href="{base}#schedule">年間スケジュール</a> ／ <a href="{base}terms/">利用規約・キャンセルポリシー</a></p>
  <p>© 2027 ZERO METHODOLOGY / TOTAL BODY FITNESS THEORY</p>
</footer>
<div class="sticky-cta">{sticky}</div>
</body>
</html>
'''


def card(s, base):
    url = f'{base}seminars/{s["slug"]}/'
    topics = '|'.join(s.get('topics') or [])
    tags = ''.join(f'<span class="tag-topic">{E(t)}</span>' for t in s.get('topics') or [])
    return f'''<article class="card fade" data-month="{s['month']}" data-topics="{E(topics)}">
  <img src="{base}{s['image']}" alt="{E(s['image_alt'])}" loading="lazy" width="800" height="500">
  <div class="card-body">
    <div class="lv">{s['month']}月｜{E(s['level'])}</div>
    <h3>{E(s['name'])}</h3>
    <a class="btn" href="{url}" aria-label="{E(s['name'])}のセミナー詳細を見る">セミナー詳細を見る</a>
    <p>{E(s['summary'])}</p>
    <dl>
      <dt>日程</dt><dd>{E(s['date'])}（{E(s['place'])}）</dd>
      <dt>形式</dt><dd>{E(s['format'])}</dd>
      <dt>受講条件</dt><dd>{E(s['condition'])}</dd>
      <dt>受付</dt><dd>{E(status(s))}</dd>
    </dl>
    <div class="tags">{tags}</div>
  </div>
</article>'''


def now_open(base):
    items = ''
    for s in SEMS:
        if not can_apply(s):
            continue
        dl = (s.get('outline') or {}).get('deadline', '')
        dl_html = f'<p class="no-dl">申込期限：{E(dl)}</p>' if dl else ''
        items += f'''<div class="no-item">
    <p class="no-badge">受付中</p>
    <h3>{s['month']}月｜{E(s['name'])}</h3>
    <p class="no-date">{E(s['date'])}｜{E(s['place'])}｜{E(s['format'])}</p>
    {dl_html}
    <div class="btns">
      {cta(s, base)}
      <a class="btn" href="{base}seminars/{s['slug']}/">講座の詳細を見る</a>
    </div>
  </div>'''
    if not items:
        items = f'<div class="no-item"><p class="no-date">現在、受付中の講座はありません。受付開始は公式LINEでお知らせします。</p><div class="btns">{line_button(base)}</div></div>'
    return f'''<section class="now-open" id="now-open" aria-labelledby="now-open-h">
  <div class="wrap">
    <p class="eyebrow">NOW OPEN</p>
    <h2 id="now-open-h">受付中の講座</h2>
    {items}
  </div>
</section>
'''


def build_index():
    base = ''
    rows = ''
    for s in SEMS:
        place_cls = 'chip place-kochi' if s['place'] != '東京' else 'chip'
        rows += f'''<div class="row">
  <div class="m">{s['month']:02d}</div>
  <div class="d">{E(s['date'])}</div>
  <div class="t"><a href="seminars/{s['slug']}/" aria-label="{E(s['name'])}の詳細ページ">{E(s['name'])}</a><small>{E(s['format'])}｜受講条件：{E(s['condition'])}</small></div>
  <div class="s"><span class="{place_cls}">{E(s['place'])}</span> <span class="chip status">{E(RELEASE_OF[s['slug']]['month'])}受付開始</span></div>
</div>
'''
    cards = '\n'.join(card(s, base) for s in SEMS)
    month_opts = ''.join(f'<option value="{s["month"]}">{s["month"]}月：{E(s["name"])}</option>' for s in SEMS)
    topic_btns = ''.join(f'<button type="button" class="topic" aria-pressed="false" data-topic="{E(t)}">{E(t)}</button>' for t in SITE['topics'])
    rel = ''
    for r in SITE['release']:
        items = ''.join(f'<li><a href="seminars/{x}/">{E(BY[x]["name"])}</a></li>' for x in r['slugs'])
        rel += f'<div class="rel"><div class="when">{E(r["month"])}</div><div>{E(r["label"])}</div><ul>{items}</ul></div>'
    certs = ''.join(f'<li>{E(c)}</li>' for c in INS['certs_private'])
    trains = ''.join(f'<li>{E(c)}</li>' for c in INS['trainings'])
    acts = ''.join(f'<li>{E(c)}</li>' for c in INS['activities'])
    out = head('ZERO式 2027 年間セミナー｜東京から、ZERO式を学ぶ一年。',
               'トレーナー・セラピストのためのZERO式セミナー。2027年は東京を中心に、手・足の入門講座からZERO式-ヘッドコンディショニング極、関節調整法、ZERO RECOVERYまで、毎月1講座を開催します。', base)
    out += f'''<main id="main">
<section class="hero">
  <div class="hero-photo" style="background-image:url('images/hero-assessment.jpg')" role="img" aria-label="受講者の肩まわりを評価する講師・原口慶篤"></div>
  <div class="hero-grad" aria-hidden="true"></div>
  <div class="wrap">
    <p class="hero-year">ZERO SEMINAR 2027</p>
    <h1>東京から、<br>ZERO式を学ぶ一年。</h1>
    <p class="hero-sub">トレーナー・セラピストなど、身体に関わる専門職の方へ。<br>「触れる手」をつくる入門講座から、ZERO式の技術を統合する上位講座まで。2027年は東京を中心に、毎月1講座を開催します。</p>
    <ul class="hero-facts">
      <li>全12講座・各講座は年1回の開催</li>
      <li>東京開催（7月の合宿のみ開催地未定）</li>
      <li>土日中心（7月の合宿は月・祝を含む）</li>
    </ul>
    <div class="btns">
      <a class="btn solid" href="#schedule">年間スケジュールを見る</a>
      {line_button(base, "公式LINEで受付案内を受け取る", "btn")}
    </div>
  </div>
  <button class="motion-toggle" type="button" aria-pressed="false">背景の動きを停止</button>
</section>

<section class="sec-ivory lp-sec" aria-labelledby="top-pains-h"><div class="wrap narrow fade">
  <p class="eyebrow">YOUR CONCERNS</p>
  <h2 id="top-pains-h">こんな悩みはありませんか？</h2>
  <ul class="pains">
    <li>技術を学んでも、現場でどう組み合わせればいいかわからない</li>
    <li>施術の前後で、変化を確かめる方法がない</li>
    <li>講座ごとに考え方がバラバラで、一つにつながらない</li>
    <li>次に何を学べばいいか、順番がわからない</li>
  </ul>
  <p class="lp-answer">ZERO式は、すべての講座を<strong>「評価 → 介入 → 再評価」</strong>の同じ流れで組み立てています。<br>1年かけて、手・足の入門から、全身の施術を設計する統合講座まで、順番に学べます。</p>
</div></section>

{now_open(base)}
<section class="sec-ivory">
  <div class="wrap intro fade">
    <img src="images/lecture-talk.jpg" alt="{E(INS['photo_alt'])}" width="440" height="587" loading="lazy">
    <div>
      <p class="eyebrow">INSTRUCTOR</p>
      <p class="name">{E(INS['name'])}<span style="font-size:.85rem;margin-left:10px;color:var(--ink-sub)">{E(INS['kana'])}</span></p>
      <p class="role">{E(' ／ '.join(INS['titles']))}<br>{E(INS['job'])}</p>
      <p>全講座を担当する講師です。パーソナルトレーナー・整体師として12年、現場でお客様に向き合いながら、人体解剖実習やオステオパシーで学びを重ねてきました。その経験を、トレーナー・セラピストが<span class="mk">現場で使える技術</span>として伝えています。</p>
      <a href="#instructor">講師の詳しいプロフィールを見る</a>
    </div>
  </div>
</section>

<section>
  <div class="wrap">
    <p class="eyebrow">LEARNING PATH</p>
    <h2>ZERO式で学べること</h2>
    <p class="lead">ZERO式の講座は、入門から統合までの段階に分かれています。<span class="mk">興味や目的に合わせて</span>講座を選べます。すべてを順番に受講する必要はありません。必要な修了歴や参加日数は、各講座の受講条件をご確認ください。</p>
    <div class="steps">
      <div class="step fade"><div class="lv">STEP 1｜入門</div><h3>手・足をつくる</h3><p>ZERO式-ハンドベースコンディショニング／ZERO式-フットベースコンディショニング。受講条件なし。</p></div>
      <div class="step fade"><div class="lv">STEP 2｜基幹</div><h3>ZERO式-ヘッドコンディショニング極</h3><p>ZERO式の中心となる技術。受講条件なし。</p></div>
      <div class="step fade"><div class="lv">STEP 3｜応用・上位</div><h3>姿勢・経絡・関節・内臓</h3><p>美姿勢、経絡ストレッチ、関節調整法、内臓調整など。関節調整法ADVANCEはBASIC修了者が対象。</p></div>
      <div class="step fade"><div class="lv">STEP 4｜統合</div><h3>ZERO RECOVERY</h3><p>ZERO式の技術を統合する最上位講座。ZERO式-ヘッドコンディショニング極の修了者が対象。</p></div>
    </div>
    <p class="cond">事前の修了歴が必要な講座：ZERO式-関節調整法 ADVANCE（BASIC修了者）／ZERO式-ZERO RECOVERY 第2期（ZERO式-ヘッドコンディショニング極の修了者）</p>
  </div>
</section>

<section id="schedule" class="sec-charcoal">
  <div class="wrap">
    <p class="eyebrow">2027 SCHEDULE</p>
    <h2>年間スケジュール</h2>
    <p class="lead">各講座は年1回、1ヶ月に1講座の開催です。会場は<span class="mk">東京</span>です（7月の合宿のみ開催地未定。決まり次第お知らせします）。会場の詳細は、お申し込みの締め切り後、ご入金を確認した方にご案内します。</p>
    <div class="sched">
{rows}    </div>
    <p class="note">※日程は予定です。変更がある場合は公式LINEでお知らせします。</p>
  </div>
</section>

<section id="instructor" class="sec-ivory">
  <div class="wrap profile">
    <figure class="fade">
      <img src="images/lecture-skeleton.jpg" alt="骨格模型を使って骨盤と背骨を説明する原口慶篤" width="800" height="1000" loading="lazy">
      <figcaption>セミナーでの講義の様子</figcaption>
    </figure>
    <div>
      <p class="eyebrow">PROFILE</p>
      <h2>{E(INS['name'])}</h2>
      <p class="role" style="color:var(--ink-sub)">{E(' ／ '.join(INS['titles']))}<br>{E(INS['job'])}</p>
      <p>パーソナルトレーナー・整体師として12年、現場でお客様の身体に向き合ってきました。人体解剖実習には5回参加し、オステオパシーではスラスト（BASIC・ADVANCE）と内臓調整を学んでいます。教科書の知識を、実際の身体で確かめてきた経験が、ZERO式の講座の土台です。</p>
      <p>ZERO式で大切にしているのは、<span class="mk">目の前の一人をよく見て、必要なことを、必要な分だけ</span>行うこと。技術を選ぶ理由にも、手を止める判断にも責任を持つ姿勢を、技術と一緒に伝えています。</p>
      <div class="pf-block"><h3>主な活動・指導実績</h3><ul>{acts}</ul></div>
      <div class="pf-block"><h3>民間資格</h3><ul>{certs}</ul></div>
      <div class="pf-block"><h3>研修・講習の受講歴</h3><ul>{trains}</ul></div>
      <p class="pf-note">※整体師は国家資格ではありません。</p>
    </div>
  </div>
</section>

<section id="seminars">
  <div class="wrap">
    <p class="eyebrow">SEMINARS</p>
    <h2>セミナー一覧</h2>
    <div class="common-info">
      <p><strong>対象：</strong>トレーナー・セラピストなど、身体に関わる専門職の方（受講条件のある講座は各カードに記載）</p>
      <p><strong>料金・時間・定員：</strong>各講座の受付開始時にご案内します。会場の詳細は、お申し込みの締め切り後、ご入金を確認した方にご案内します。講座の内容とカリキュラムは「セミナー詳細を見る」からご確認ください。</p>
      <p><strong>ZERO MEMBERS 有料会員：</strong>2027年の対象セミナーを通常受講料の15％OFFで受講いただけます（一般の方は通常価格）。<a href="#members">会員特典について</a></p>
    </div>
    <form class="filter" aria-label="セミナーの絞り込み" hidden>
      <div class="filter-row">
        <label for="f-month">開催月</label>
        <select id="f-month"><option value="">すべての月</option>{month_opts}</select>
      </div>
      <fieldset class="filter-row"><legend>学びたい内容</legend><div class="topic-btns">{topic_btns}</div></fieldset>
      <div class="filter-foot"><p class="count" role="status" aria-live="polite">全{len(SEMS)}講座を表示中</p><button type="button" class="btn reset">すべて表示に戻す</button></div>
    </form>
    <div class="cards">
{cards}
    </div>
    <p class="empty" hidden>条件に合う講座はありません。「すべて表示に戻す」で全講座を表示できます。</p>
    <p class="note">※カードの写真は過去のセミナーの様子です。</p>
  </div>
</section>

<section id="entry" class="sec-ivory">
  <div class="wrap">
    <p class="eyebrow">ENTRY</p>
    <h2>受付開始時期と、お申し込みの流れ</h2>
    <p class="lead">各講座の受付は、開催月の2ヶ月前に開始します（例：1月の講座は2026年11月、12月の講座は2027年10月）。受付期間は、受付開始から1週間です（定員に達した場合は、期間内でも締め切ることがあります）。受付開始のお知らせは公式LINEでお届けします。</p>
    <div class="release">{rel}</div>
    <ol class="flow">
      <li>公式LINEで受付開始の案内を受け取る</li>
      <li>各講座の申込フォームから送信</li>
      <li>案内メールに沿ってお支払い（銀行振込・クレジットカード。分割は銀行振込のみ）</li>
      <li>入金確認後、正式申込完了</li>
    </ol>
    {members_box(base)}
  </div>
</section>

<section class="line-cta">
  <div class="wrap narrow">
    <p class="eyebrow">OFFICIAL LINE</p>
    <h2>受付開始のお知らせは、公式LINEから。</h2>
    <p class="lead">{'現在、2027年の講座はすべて受付前です。' if all(x.get('status','before')=='before' for x in SEMS) else '受付中の講座は各詳細ページからお申し込みいただけます。'}受付開始のご案内を公式LINEでお届けします。</p>
    <div class="btns">{line_button(base)}</div>
  </div>
</section>
</main>
'''
    out += foot(base, f'<a class="btn" href="#schedule">年間日程</a>{line_button(base, "LINE受付案内")}')
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write('\n'.join(line.rstrip() for line in out.split('\n')))


def related_note(cur, x):
    pairs = {('kansetsu-basic', 'kansetsu-advance'): '続けて受講（BASIC修了が条件）',
             ('kansetsu-advance', 'kansetsu-basic'): 'ADVANCEの受講条件となる講座',
             ('zero-recovery', 'kiwami'): 'ZERO RECOVERYの受講条件',
             ('kiwami', 'zero-recovery'): '極の修了者が進める統合講座'}
    return pairs.get((cur, x), '')


COPY = json.load(open(os.path.join(ROOT, 'data', 'lp_copy.json'), encoding='utf-8'))


def curriculum_html(s):
    li = lambda xs: ''.join(f'<li>{E(x)}</li>' for x in xs)
    cur = s.get('curriculum')
    if not cur:
        return '<p class="ref-note">カリキュラム（講義と実技の順序）は確認中です。確定次第このページでご案内します。</p>'
    if cur.get('days'):
        body = '<div class="acc">' + ''.join(f'<details><summary>{E(d["title"])}</summary><ol class="dots">{li(d["items"])}</ol></details>' for d in cur['days']) + '</div>'
    elif cur.get('chapters'):
        body = '<div class="acc">' + ''.join(f'<details><summary>{E(c["title"])}</summary><ul class="dots">{li(c["items"])}</ul></details>' for c in cur['chapters']) + '</div>'
    elif cur.get('blocks'):
        body = '<div class="acc blocks">' + ''.join(
            f'<details><summary>{E(b["title"])}<span>{E(b["summary"])}</span></summary>'
            + ''.join(f'<h4>{E(c["title"])}</h4><ul class="dots">{li(c["items"])}</ul>' for c in b['chapters'])
            + '</details>' for b in cur['blocks']) + '</div>'
    else:
        body = f'<ol class="flow-list">{li(cur["steps"])}</ol>'
    notes = ''
    if cur.get('reference'):
        notes += '<p class="ref-note">過去の講座内容をもとにした参考カリキュラムです。2027年の実施内容は確定後に更新します。' + ('時間配分は受講者の方に別途ご案内します' if s.get('status')=='open' else '時間配分は受付開始時にご案内します') + '。</p>'
    if cur.get('plan'):
        notes += '<p class="ref-note">2027年に向けて設計中のカリキュラム案です。時間配分・実技の詳細・各項目を扱う深さは、' + ('受講者の方に別途ご案内します。' if s.get('status')=='open' else '受付開始時にご案内します。') + '</p>'
    for k in ('source_note', 'extra'):
        if cur.get(k):
            notes += f'<p class="ref-note">{E(cur[k])}</p>'
    return body + notes


def build_detail(s):
    base = '../../'
    c = COPY[s['slug']]
    li = lambda xs: ''.join(f'<li>{E(x)}</li>' for x in xs)
    title = f'{s["name"]}｜ZERO式 2027 年間セミナー'
    desc = f'{s["name"]}（{s["date"]}・{s["place"]}）。{c["promise"]}'
    out = head(title, desc, base)
    cta_main = cta(s, base)
    st = s.get('status', 'before')
    o = s.get('outline') or {}
    cap = o.get('capacity', '').split('（')[0]
    chips = [s['date'], s['place'], s['format']] + ([f'定員{cap}'] if cap else [])
    chip_html = ''.join(f'<li>{E(x)}</li>' for x in chips)
    if can_apply(s):
        dl = o.get('deadline', '')
        state = f'<p class="fv-state"><span class="st st-open">受付中</span>{("申込期限：" + E(dl)) if dl else ""}</p>'
    else:
        nxt = '受付開始は公式LINEでお知らせします' if st == 'before' else '次回のご案内は公式LINEでお知らせします'
        state = f'<p class="fv-state"><span class="st st-{st}">{E(status(s))}</span>{nxt}</p>'
    price = o.get('price', '')
    cur = s.get('curriculum') or {}

    # 1. ファーストビュー
    out += f'''<main id="main">
<section class="lp-fv">
  <div class="lp-fv-bg" style="background-image:url('{base}{quote(s['image'])}')" role="img" aria-label="{E(s['image_alt'])}"></div>
  <div class="lp-fv-grad" aria-hidden="true"></div>
  <div class="wrap">
    <p class="crumb"><a href="{base}">ZERO式 2027</a> ／ {s['month']}月の講座</p>
    <p class="fv-who">{E(s['target'])}へ</p>
    <h1>{E(s['name'])}</h1>
    <p class="fv-promise">{E(c['promise'])}</p>
    <ul class="chips">{chip_html}</ul>
    {state}
    <p class="fv-price">{E(price)}<span>ZERO MEMBERS 有料会員は15％OFF</span></p>
    <div class="btns">{cta_main}</div>
  </div>
</section>
'''
    # 2. 悩み
    out += f'''<section class="sec-ivory lp-sec"><div class="wrap narrow fade">
  <p class="eyebrow">YOUR CONCERNS</p>
  <h2>こんな悩みはありませんか？</h2>
  <ul class="pains">{li(c['pains'])}</ul>
</div></section>
'''
    # 3. 原因
    out += f'''<section class="sec-charcoal lp-sec lp-center"><div class="wrap narrow fade">
  <p class="eyebrow">WHY</p>
  <h2>{E(c['cause'][0])}<br><span class="mk-gold">{E(c['cause'][1])}</span></h2>
  <p class="lead">{E(c['cause_text'])}</p>
</div></section>
'''
    # 4. 解決
    steps = ''.join(f'<li><span class="n">{i}</span><strong>{E(a)}</strong><small>{E(b)}</small></li>' for i, (a, b) in enumerate(c['steps'], 1))
    out += f'''<section class="sec-ivory lp-sec"><div class="wrap fade">
  <p class="eyebrow">SOLUTION</p>
  <h2>この講座では、3つのステップで練習します。</h2>
  <ol class="lp-steps">{steps}</ol>
  <p class="lp-sub">{E(s['summary'])}</p>
</div></section>
'''
    # 5. 得られるもの
    ben = ''.join(f'<li><strong>{E(a)}</strong><span>{E(b)}</span></li>' for a, b in c['benefits'])
    out += f'''<section class="sec-charcoal lp-sec"><div class="wrap fade">
  <p class="eyebrow">BENEFITS</p>
  <h2>この講座で、手にするもの</h2>
  <ul class="benefits">{ben}</ul>
  <p class="note">※講座で扱う範囲を示すものです。技術の習得や施術の効果を保証するものではありません。</p>
</div></section>
'''
    # 6. 変化 + 中間CTA
    ch = ''.join(f'<li><span class="b">{E(a)}</span><span class="arrow" aria-hidden="true">→</span><span class="a">{E(b)}</span></li>' for a, b in c['change'])
    out += f'''<section class="sec-ivory lp-sec"><div class="wrap narrow fade">
  <p class="eyebrow">BEFORE / AFTER</p>
  <h2>受講の前と後で、変わること</h2>
  <ul class="change" aria-label="受講前と受講後">{ch}</ul>
  <p class="note">※講座で学ぶ評価・判断・指導の変化を示すものです。施術の効果を保証するものではありません。</p>
  <div class="btns lp-mid">{cta_main}</div>
</div></section>
'''
    # 8. 原口が教える意味
    certs = '、'.join(x.split('（')[0] for x in INS['certs_private'])
    out += f'''<section id="instructor" class="sec-charcoal lp-sec"><div class="wrap narrow intro fade">
  <img src="{base}{INS['photo']}" alt="{E(INS['photo_alt'])}" width="440" height="587" loading="lazy">
  <div>
    <p class="eyebrow">WHY ZERO</p>
    <h2 class="h-sm">{E(c['why'])}</h2>
    <p class="name">{E(INS['name'])}</p>
    <p class="role">{E(' ／ '.join(INS['titles']))}<br>{E(INS['job'])}</p>
    <p class="lp-sub">民間資格：{E(certs)}。人体解剖実習（5回）、オステオパシーを受講。<a href="{base}#instructor">詳しいプロフィール</a></p>
  </div>
</div></section>
'''
    # 9. 講座の中身
    content = ''
    if s.get('lecture') or s.get('practice'):
        content = (f'<div class="two-col"><div><h3>講義</h3><ul class="dots">{li(s.get("lecture", []))}</ul></div>'
                   f'<div><h3>実技</h3><ul class="dots">{li(s.get("practice", []))}</ul></div></div>')
        if cur.get('reference'):
            content += '<p class="ref-note">過去の講座資料にもとづく内容です。2027年の内容は確定後に更新します。</p>'
        if cur.get('plan'):
            content += '<p class="ref-note">2027年カリキュラム案にもとづく内容です。過去に開催した講座の内容ではありません。</p>'
    goals = f'<details class="fold"><summary>学習目標を見る</summary><ul class="checks">{li(s["goals"])}</ul></details>' if s.get('goals') else ''
    history = ''
    if s.get('past'):
        history = ('<details class="fold"><summary>これまでの開催</summary><p>' + E(s['past']) +
                   '</p><small>上記は2027年の募集内容とは異なります。今回の条件は開催概要をご確認ください。</small></details>')
    out += f'''<section id="content" class="sec-ivory lp-sec"><div class="wrap fade">
  <p class="eyebrow">PROGRAM</p>
  <h2>講座の中身</h2>
  {content}
  <h3 id="curriculum" class="h-cur">カリキュラム</h3>
  {curriculum_html(s)}
  <div id="goals">{goals}</div>
  <details id="diff" class="fold"><summary>ほかのZERO式講座との違い</summary><p>{E(s['diff'])}</p></details>
  {history}
</div></section>
'''
    # 10. 対象
    out += f'''<section id="for-you" class="sec-charcoal lp-sec"><div class="wrap narrow fade">
  <p class="eyebrow">FOR YOU</p>
  <h2>こんな方に向いています</h2>
  <ul class="checks">{li(s['for_whom'])}</ul>
  <ul class="chips chips-cond"><li>対象：{E(s['target'])}</li><li>受講条件：{E(s['condition'])}</li></ul>
</div></section>
'''
    # 11. オファー
    rows = ''.join(f'<tr><th scope="row">{lbl}</th><td>{ov(s, k)}</td></tr>' for k, lbl in OUTLINE_ROWS if k not in ('payment', 'cancel'))
    fold_rows = ''.join(f'<tr><th scope="row">{lbl}</th><td>{ov(s, k)}</td></tr>' for k, lbl in OUTLINE_ROWS if k in ('payment', 'cancel'))
    out += f'''<section id="outline" class="sec-ivory lp-sec"><div class="wrap narrow">
  <p class="eyebrow">OFFER</p>
  <h2>受講料と開催概要</h2>
  <p class="offer-price">{E(price)}</p>
  {members_box(base, full=False)}
  <table class="outline">
    <tr><th scope="row">日程</th><td>{E(s['date'])}</td></tr>
    <tr><th scope="row">開催地</th><td>{E(s['place'])}</td></tr>
    <tr><th scope="row">形式</th><td>{E(s['format'])}</td></tr>
    <tr><th scope="row">受講条件</th><td>{E(s['condition'])}</td></tr>
    {rows}
    <tr><th scope="row">受付状況</th><td>{E(status(s))}</td></tr>
  </table>
  <details class="fold"><summary>お支払い・キャンセルについて</summary><table class="outline">{fold_rows}</table><p><a href="{base}terms/">利用規約・キャンセルポリシー</a></p></details>
  <div class="btns lp-mid">{cta_main}</div>
</div></section>
'''
    # 12. FAQ
    if s.get('faq'):
        fq = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in s['faq'])
        out += f'''<section id="faq" class="sec-charcoal lp-sec faq"><div class="wrap narrow">
  <p class="eyebrow">FAQ</p>
  <h2>よくある質問</h2>
  {fq}
</div></section>
'''
    # 13. 最後のCTA
    rel = [BY[x] for x in s.get('related', []) if x in BY and x != s['slug']][:3]
    rl = ''
    for x in rel:
        note = related_note(s['slug'], x['slug'])
        rl += f'<a href="{base}seminars/{x["slug"]}/"><small>{E(x["date"])}{("｜" + note) if note else ""}</small>{E(x["name"])}</a>'
    tail = '' if can_apply(s) else ('受付開始のご案内を公式LINEでお届けします。' if st == 'before' else '次回のご案内を公式LINEでお届けします。')
    out += f'''<section class="sec-ivory lp-sec lp-center lp-final"><div class="wrap narrow">
  <p class="eyebrow">ENTRY</p>
  <p class="final-pain">{E(c['pains'][0])}。</p>
  <h2>{E(c['promise'])}</h2>
  <p class="lead">{E(s['date'])}｜{E(s['place'])}｜{E(s['format'])}<br>{E(status(s))}{("。" + tail) if tail else ""}</p>
  <div class="btns">{cta_main}<a class="btn" href="{base}#schedule">年間スケジュールを見る</a></div>
</div>
<div class="wrap" style="margin-top:48px;text-align:left"><h3>関連する講座</h3><div class="related">{rl}</div>
<p class="photo-note">写真：{E(s.get('photo_caption', '過去のセミナーの様子'))}</p></div>
</section>
</main>
'''
    sticky_right = cta(s, base, short=True) if can_apply(s) else line_button(base, 'LINE受付案内' if st == 'before' else 'LINE次回案内')
    out += foot(base, f'<a class="btn" href="{base}#schedule">年間日程</a>{sticky_right}')
    d = os.path.join(ROOT, 'seminars', s['slug'])
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write('\n'.join(line.rstrip() for line in out.split('\n')))


TERMS = [
    ('第1条（適用）', ['本規約は、零 -ZERO-（以下「主催者」）が開催するZERO式 2027 年間セミナー（以下「講座」）の受講に関する条件を定めるものです。', '講座に申し込んだ方（以下「受講者」）は、本規約に同意したものとみなします。']),
    ('第2条（申込と成立）', ['申込は、各講座ページに掲載する申込フォーム（Googleフォーム）から行います。', '受講契約は、主催者が受講料の入金を確認した時点で成立します（分割払いの場合は、初回分の入金を確認した時点）。', '定員に達した場合は、受付を締め切ることがあります。']),
    ('第3条（受講料）', ['受講料は各講座ページに記載の金額（税込）です。', 'お支払いは、銀行振込またはクレジットカードです。お支払い方法は、申込後にメールでご案内します。', '分割払い（銀行振込のみ）の場合は、25日ごとにお振り込みいただき、開催日までにお支払いを完了してください。', '振込手数料は受講者の負担です。', '合宿の宿泊・食事・交通費は受講料に含みません。']),
    ('第4条（キャンセルと返金）', ['受講者の都合によるキャンセルは、次のとおり返金します。', '開催日の31日前まで：受講料の全額（振込手数料を除く）', '開催日の30日前〜8日前：受講料の50%', '開催日の7日前〜当日、および連絡のない欠席：返金なし', 'キャンセルの連絡は、公式LINEまたは申込時にご案内する連絡先にお願いします。連絡を受けた日を基準に計算します。', '分割払いの途中でキャンセルした場合、返金額は、上記の割合で計算した額と、すでにお支払いいただいた額のうち、少ないほうとします。キャンセル後の残りのお支払いは不要です。', '返金は、キャンセルの連絡を受けてから30日以内に振込で行います。']),
    ('第5条（主催者による中止・変更）', ['講師の体調不良、天災、感染症の流行など、やむを得ない理由で講座を中止する場合は、お支払いいただいた受講料の全額を返金します。', '日程・会場・内容を変更する場合は、決まり次第お知らせします。変更により受講できない場合は、お支払いいただいた受講料の全額を返金します。', '受講料以外の費用（交通費・宿泊費など）は補償しません。']),
    ('第6条（受講中の注意）', ['講座で扱う内容は、医療行為や診断・治療の代わりになるものではありません。', '体調に不安がある方、通院中の方は、事前にお知らせください。', '実技の練習は講師の指示に従って行ってください。指示に従わずに生じた事故やけがについて、主催者は責任を負いません。', '講座中に体調が悪くなった場合は、すぐに講師またはスタッフにお知らせください。']),
    ('第7条（禁止事項）', ['講座の無断での録音・録画・撮影', '配布資料やアーカイブ動画の転載・複製・第三者への共有', '講座の内容を、主催者の許可なく有料・無料を問わずセミナーや教材として提供すること', 'ほかの受講者や講師への迷惑行為、営業・勧誘行為', '上記に違反した場合、受講をお断りすることがあります。この場合、受講料は返金しません。']),
    ('第8条（撮影と写真の利用）', ['主催者は記録や告知のために講座を撮影することがあります。', '受講者が写った写真・動画を告知に使う場合は、事前にご本人の同意を得ます。']),
    ('第9条（個人情報）', ['申込時にお預かりした個人情報は、講座の運営と連絡、主催者からのご案内にのみ使用し、法令に基づく場合を除いて第三者に提供しません。']),
    ('第10条（規約の変更）', ['主催者は、必要に応じて本規約を変更することがあります。変更後の規約は、本ページに掲載した時点から適用します。']),
]


def build_terms():
    base = '../'
    out = head('利用規約・キャンセルポリシー｜ZERO式 2027 年間セミナー', 'ZERO式 2027 年間セミナーの利用規約とキャンセルポリシーです。', base)
    body = ''.join(f'<h2>{E(t)}</h2><ul class="dots">' + ''.join(f'<li>{E(x)}</li>' for x in xs) + '</ul>' for t, xs in TERMS)
    out += f'<main id="main"><section class="sec-ivory"><div class="wrap narrow"><h1>利用規約・キャンセルポリシー</h1>{body}<p>2026年11月 制定</p></div></section></main>\n'
    out += foot(base, line_button(base, 'LINEで問い合わせる'))
    d = os.path.join(ROOT, 'terms')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(out)


if __name__ == '__main__':
    build_terms()
    build_index()
    for s in SEMS:
        build_detail(s)
    print('built: index.html +', len(SEMS), 'detail pages')
