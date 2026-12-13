#!/usr/bin/env python3
"""data/seminars.json からトップページと各セミナー詳細ページを生成する。

使い方:  python3 build.py
日程・受講条件などは data/seminars.json だけを編集すれば、全ページに反映される。
詳細ページは seminars/<slug>/index.html に出力するので、GitHub Pages で
/seminars/<slug>/ に直接アクセス・再読み込みしても 404 にならない。
"""
import json
import re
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


def BR(t):
    """FV・強調文・最後の案内：文末の句点を外し、文の区切りは改行で表す。"""
    parts = [p for p in str(t).replace('｜', '。').split('。') if p.strip()]
    return ''.join(f'<span class="ln">{E(p)}</span>' for p in parts) if '｜' in str(t) else '<br>'.join(E(p) for p in parts)


def mid_cta(s, base):
    st = s.get('status', 'before')
    if can_apply(s):
        return f'<div class="btns lp-mid">{cta(s, base)}</div>'
    if st == 'before':
        return f'<div class="btns lp-mid">{line_button(base)}</div>'
    return (f'<div class="lp-mid closed-box"><p><strong>この講座の受付は終了しました。</strong></p>'
            f'<div class="btns">{line_button(base, "公式LINEで次回の案内を受け取る")}</div></div>')


def members_box(base, full=True):
    """ZERO MEMBERS 有料会員特典（2027年）。料金表や会員価格の金額は載せない。"""
    if not full:
        return (f'<p class="members-note"><strong>ZERO MEMBERS 有料会員特典：</strong>有料会員は、2027年の対象セミナーを通常受講料の15％OFFで受講いただけます。会員でなくても、再受講の方は35％OFF（MEMBERS会員は合計50％OFF）です。1月のハンドベースコンディショニングは再受講割引の対象外です。'
                f'割引対象外のお申し込みは通常価格です。<a href="{base}#members">会員特典について</a></p>')
    return f'''<div id="members" class="members fade">
  <h3>ZERO MEMBERS 有料会員特典</h3>
  <div class="members-compare" role="list">
    <div class="mc" role="listitem"><span class="mc-who">一般の方</span><span class="mc-what">通常受講料</span></div>
    <div class="mc mc-member" role="listitem"><span class="mc-who">ZERO MEMBERS 有料会員</span><span class="mc-what">通常受講料の15％OFF</span></div>
  </div>
  <p class="retake-note"><span class="mb-badge">再受講35％OFF</span>会員でなくても、以前に受講された講座を再受講する方は通常受講料の35％OFFです。ZERO MEMBERS有料会員は合計50％OFFになります。ヘッドコンディショニング極は、2026年の受講者が対象です。1月のハンドベースコンディショニングは再受講割引の対象外です。</p>
  <p>継続して学ぶ皆さまの、現場での実践と技術の習得を応援します。</p>
  <details class="fold"><summary>割引のほかに、会員になると</summary>
  <ul class="members-list">
    <li>会員限定の講義（107本以上・毎月追加／音声でも聴けます）</li>
    <li>毎月のZoom勉強会と症例相談（アーカイブあり）</li>
    <li>会員限定オープンチャットで講師に直接質問・相談</li>
  </ul>
  <p class="members-price">月額4,980円（税込）</p></details>
  <p><a class="btn" href="https://noriatsu3377-hue.github.io/ZERO-/members.html" rel="noopener">ZERO MEMBERSについて詳しく見る</a></p>
  <p class="members-sub">割引対象外のお申し込みは通常価格でのご案内となります。早期申込割引はありません。各講座の受講料・定員は、各講座の詳細ページでご確認ください。<br>※無料の公式LINE登録や無料コミュニティへの参加は、有料会員割引の対象ではありません。</p>
</div>'''


def ov(s, key):
    v = (s.get('outline') or {}).get(key, '')
    return E(v) if v else (PENDING_TXT if s.get('status', 'before') == 'before' else '未定')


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
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;500&family=Noto+Sans+JP:wght@400;500&family=Noto+Serif+JP:wght@500;700&display=swap">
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
    <h2 id="now-open-h">受付中の講座</h2>
    {items}
  </div>
</section>
'''


def section_classes():
    """Assign colors in rendered order; omitted sections consume no color."""
    index = 0

    def next_class():
        nonlocal index
        color = 'sec-charcoal' if index % 2 == 0 else 'sec-ivory'
        index += 1
        return color

    return next_class


def course_short(s):
    cc = (DRAFT or CONFIRMED).get('courses', {}).get(s['slug'])
    return (cc.get('short') or cc.get('desc')) if cc else s['catch']


def fee_short(s):
    p = (s.get('outline') or {}).get('price') or s.get('price', '')
    return p.split('。')[0].split('／2026')[0]


def build_index():
    base = ''
    section_class = section_classes()
    open_courses = [s for s in SEMS if can_apply(s)]
    open_ctas = ''.join(cta(s, base) for s in open_courses)

    def open_section():
        if not open_courses:
            return ''
        return now_open(base).replace('class="now-open"', f'class="now-open {section_class()}"', 1)

    rows = ''
    for s in SEMS:
        st = s.get('status', 'before')
        cond = s['condition']
        if cond.startswith('事前の受講条件なし（'):
            cond = cond[len('事前の受講条件なし（'):-1]
        cond_html = '' if cond.startswith('なし') else f'<span class="req">受講条件：{E(cond)}</span>'
        rows += f'''<div class="row">
  <div class="m">{s['month']}月</div>
  <div class="d">{E(s['date'])}</div>
  <div class="t"><a href="seminars/{s['slug']}/">{E(s['name'])}</a><small>{E(course_short(s))}</small><span class="fee">受講料：{E(fee_short(s))}</span>{cond_html}</div>
  <div class="s"><span class="chip">{E(s['place'])}</span> <span class="chip">{E(s['format'])}</span> <span class="chip status st-{st}">{E(status(s))}</span></div>
  <div class="go"><a class="btn" href="seminars/{s['slug']}/" aria-label="{E(s['name'])}の詳細を見る">詳細を見る</a></div>
</div>
'''
    rel = ''
    for r in SITE['release']:
        rel += f'<div class="rel"><div class="when">{E(r["month"])}</div><div>{E(r["label"])}</div></div>'

    certs = ''.join(f'<li>{E(c)}</li>' for c in INS['certs_private'])
    trains = ''.join(f'<li>{E(c)}</li>' for c in INS['trainings'])
    acts = ''.join(f'<li>{E(c)}</li>' for c in INS['activities'])
    out = head('ZERO式 2027 年間セミナー｜' + TOP['headline'].replace('｜', ' '),
               'トレーナー・セラピストのためのZERO式セミナー。2027年は東京を中心に、手・足の入門講座からZERO式-ヘッドコンディショニング極、関節調整法、ZERO RECOVERYまで、毎月1講座を開催します。', base)
    out += f'''<main id="main">
<section class="{section_class()} hero">
  <div class="hero-photo" style="background-image:url('images/hero-assessment.jpg')" role="img" aria-label="受講者の肩まわりを評価する講師・原口慶篤"></div>
  <div class="hero-grad" aria-hidden="true"></div>
  <div class="wrap">
    <p class="fv-who">{BR(TOP['sub'])}</p>
    <h1 class="hero-head">{BR(TOP['headline'])}</h1>
    <ul class="hero-facts">
      <li>東京中心（7月合宿は開催地未定）</li>
      <li>毎月1講座</li><li>評価→介入→再評価</li>
    </ul>
    <div class="btns fv-cta">
      <a class="btn solid" href="#schedule">{E(TOP['cta'])}</a>
    </div>
    <p class="fv-sublinks">{''.join(f'<a href="seminars/{x["slug"]}/">受付中：{E(x["name"])}の詳細を見る</a>' for x in open_courses)}{('<a href="' + E(SITE['line_url']) + '" rel="noopener">公式LINEで受付案内を受け取る</a>') if SITE['line_url'] else ''}</p>
  </div>
  <button class="motion-toggle" type="button" aria-pressed="false">背景の動きを停止</button>
</section>

<section id="learning" class="{section_class()}">
  <div class="wrap narrow">
    <p class="macro">鍛えるだけの<br>トレーナーの時代は<br>終わりつつあると考えています</p>
    <p class="lead">「肩がつらい」と相談されたとき<br>何を確かめ、何を選ぶか</p>
    <h2>現場で、こんな迷いはありませんか？</h2>
    <ul class="pains">
      <li>「肩がつらい」と言われると、いつものストレッチで終わってしまう</li>
      <li>前後の変化を確かめても、次に何をするか決めきれない</li>
      <li>セミナーで手技を増やしても、誰にどれを使うか迷う</li>
      <li>「なんでこれをやるんですか？」と聞かれて、うまく答えられない</li>
    </ul>
  </div>
</section>

<section class="{section_class()} lp-center">
  <div class="wrap narrow">
    <h2>技術を増やす前に<br>選ぶ手順を整える</h2>
    <p class="lead">ZERO式ではこの手順をコンディショニングと呼びます<br><small>（整体のことではありません）</small></p>
    <ol class="lp-steps steps-diagram top-steps">
      <li><span class="n">1</span><strong>確かめる</strong><small>お客様の今の状態を見る</small></li>
      <li><span class="n">2</span><strong>選ぶ</strong><small>何をするか決め、理由を伝える</small></li>
      <li><span class="n">3</span><strong>比べる</strong><small>前後の変化から次を考える</small></li>
    </ol>
    <p class="lead">12講座すべてこの手順<br>困っているテーマから1講座ずつ選べます</p>
    <details class="fold pick-fold"><summary>迷っていることから講座を選ぶ</summary>
    <ul class="pick-list">{''.join(f'<li><a href="seminars/{x["slug"]}/"><span class="pk-pain">{E(CONFIRMED["courses"][x["slug"]]["pains"][0])}</span><span class="pk-name">{x["month"]}月｜{E(x["name"])}</span></a></li>' for x in SEMS if CONFIRMED["courses"].get(x["slug"],{}).get("pains"))}</ul></details>
    <div class="btns"><a class="btn solid" href="#schedule">{E(TOP['cta'])}</a></div>
  </div>
</section>

{open_section()}

<section id="schedule" class="{section_class()}">
  <span id="seminars" class="anchor-alias" aria-hidden="true"></span>
  <div class="wrap">
    <h2>2027年の講座一覧</h2>
    {mood_strip({"mood": ["images/kiwami-1.jpg", "images/foot-1.jpg", "images/keiraku-1.jpg"], "mood_caption": "過去のセミナーの様子"}, base='')}
    <p class="lead">各講座は年1回、毎月1講座の開催です。会場は東京です（7月の合宿のみ開催地未定。決まり次第お知らせします）。</p>
    <p class="list-discount"><span class="mb-badge">2027年の受講割引</span>ZERO MEMBERS有料会員は15％OFF／再受講は35％OFF（MEMBERS会員は合計50％OFF）<br><small>※ヘッドコンディショニング極の再受講割引は、2026年の受講者が対象です。1月のハンドベースコンディショニングは再受講割引の対象外です。</small></p>
    <div class="sched">
{rows}    </div>
    <p class="note">※日程は予定です。変更がある場合は公式LINEでお知らせします。料金・定員・カリキュラムは各講座の詳細ページでご確認ください。</p>
  </div>
</section>

<section id="instructor" class="{section_class()}">
  <div class="wrap profile">
    <figure class="fade">
      <img src="images/lecture-skeleton.jpg" alt="骨格模型を使って骨盤と背骨を説明する原口慶篤" width="800" height="1000" loading="lazy">
      <figcaption>セミナーでの講義の様子</figcaption>
    </figure>
    <div>
      <h2>{E(INS['name'])}</h2>
      <p class="role">{E(' ／ '.join(INS['titles']))}<br>{E(INS['job'])}</p>
      <p>パーソナルトレーナー・整体師として12年、現場でお客様の身体に向き合ってきました。<br>人体解剖実習には5回参加し、オステオパシーではスラスト（BASIC・ADVANCE）と内臓調整を学んでいます。</p>
      <details class="fold"><summary>主な活動・指導実績</summary><ul>{acts}</ul></details>
      <details class="fold"><summary>民間資格</summary><ul>{certs}</ul></details>
      <details class="fold"><summary>研修・講習の受講歴</summary><ul>{trains}</ul></details>
      <p class="pf-note">※整体師は国家資格ではありません。</p>
    </div>
  </div>
</section>

<section id="voices" class="{section_class()}"><div class="wrap narrow">
  <h2>受講された方の声</h2>
  <p class="lead">2026年の受講者からいただいた感想の一部です（原文のまま。個人の感想です）。</p>
  <ul class="voice-list">
    <li>セミナーでは終始頭パンクしてましたが人の身体を見るポイントや見かたがガラッと変わりました！</li>
    <li>見える視野が広がり、アプローチ出来る事が格段に増えました。</li>
    <li>アプローチ方法が増えてクライアントが喜んで帰る回数が増えました！</li>
    <li>どのセミナーも脳みそが爆発するくらい、濃い内容でした！！</li>
    <li>トレーナーとして、レベルアップという言葉では足りないくらい大きく成長することができました</li>
  </ul>
  <div class="voice-long">
    <p>過去にも沢山のセミナー動画を購入したり参加したりしましたが、最終的に現場でよく使う技術や知識はのりおさんのものが多かったです。</p>
    <p class="voice-omit">（中略）</p>
    <p>1番良かったことはお客様自身が気付いていなかった体の問題に気付けたことです。</p>
  </div>
  <div class="voice-long">
    <p>のりおさんのセミナーに参加して、一番感じたのは自分の知識の少なさでした。のりおさんはそれもズバズバ言ってくれるので、本当に信頼できる先生だなと思います。</p>
    <p>ただ、これはプラスに捉えようと思っていて、より自分をブラッシュアップしていくためのいいきっかけになったと思い感謝しています。</p>
  </div>
  <p class="voice-note">※感想は受講者個人の受け止め方です。成果や施術の効果を保証するものではありません。</p>
  <div class="btns"><a class="btn solid" href="#schedule">{E(TOP['cta'])}</a></div>
</div></section>

<section aria-label="会員特典" class="{section_class()}"><div class="wrap narrow">{members_box(base)}</div></section>

<section id="entry" class="{section_class()}">
  <div class="wrap">
    <h2>受付開始時期と、お申し込みの流れ</h2>
    <p class="lead">各講座の受付は、原則として開催月の2ヶ月前に開始します（例：1月の講座は2026年11月、12月の講座は2027年10月）。講座によっては、先行して受付を始めることがあります。受付期間は、受付開始から1週間です（定員に達した場合は、期間内でも締め切ることがあります）。受付開始のお知らせは公式LINEでお届けします。</p>
    <ol class="flow">
      <li>公式LINEで受付開始の案内を受け取る</li>
      <li>各講座の申込フォームから送信</li>
      <li>案内メールに沿ってお支払い（銀行振込・クレジットカード。分割は銀行振込のみ）</li>
      <li>入金確認後、正式申込完了</li>
    </ol>
  </div>
</section>

<section id="faq" class="{section_class()} faq"><div class="wrap narrow">
<h2>よくある質問</h2>
  <details><summary>会場はいつ案内されますか？</summary><p>会場の詳細は、お申し込みの締め切り後、ご入金を確認した方にご案内します。7月の合宿は開催地未定です。</p></details>
  <details><summary>支払い方法は？</summary><p>銀行振込またはクレジットカードです。お支払い方法は、申込後にメールでご案内します。分割払いは銀行振込のみです。</p></details>
  <details><summary>キャンセルはできますか？</summary><p>開催日の31日前までは全額（振込手数料を除く）、30日前〜8日前は50％を返金します。7日前〜当日は返金なしです。分割払いなどの詳細は<a href="terms/">利用規約・キャンセルポリシー</a>をご確認ください。</p></details>
  <details><summary>受付開始はどこでわかりますか？</summary><p>受付開始のお知らせは公式LINEでお届けします。</p></details>
</div></section>

<section class="{section_class()} line-cta">
  <div class="wrap narrow">
    <h2>受付開始のお知らせは<br>公式LINEから</h2>
    <p class="lead">{'現在、2027年の講座はすべて受付前です。' if all(x.get('status','before')=='before' for x in SEMS) else '受付中の講座は各詳細ページからお申し込みいただけます。'}受付開始のご案内を公式LINEでお届けします。</p>
    <div class="btns">{line_button(base)}</div>
  </div>
</section>
</main>
'''
    out += foot(base, f'<a class="btn" href="#schedule">年間日程</a>{line_button(base, "LINE受付案内")}')
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write('\n'.join(line.rstrip() for line in out.split('\n')))


def related_note(cur, x):
    pairs = {('kansetsu-basic', 'kansetsu-advance'): '続けて受講（BASIC修了が条件）',
             ('kansetsu-advance', 'kansetsu-basic'): 'ADVANCEの受講条件となる講座',
             ('zero-recovery', 'kiwami'): 'ZERO RECOVERYの受講条件',
             ('kiwami', 'zero-recovery'): '極の修了者が進める統合講座'}
    return pairs.get((cur, x), '')


COPY = json.load(open(os.path.join(ROOT, 'data', 'lp_copy.json'), encoding='utf-8'))
# 原稿案プレビュー：ZERO_DRAFT=原稿案JSON、ZERO_OUT=出力先（公開リポジトリの外）。未設定なら公開版をそのまま生成する。
DRAFT = json.load(open(os.environ['ZERO_DRAFT'], encoding='utf-8')) if os.environ.get('ZERO_DRAFT') else None
CONFIRMED = json.load(open(os.path.join(ROOT, 'data', 'lp_confirmed.json'), encoding='utf-8'))
TOP = (DRAFT or CONFIRMED)['top']
OUT = os.environ.get('ZERO_OUT', ROOT)


def mood_strip(s, base='../../'):
    ph = s.get('mood') or []
    if not ph:
        return ''
    imgs = ''.join(f'<img src="{base}{E(x)}" alt="{E(s.get("mood_caption", "過去のセミナーの様子"))}" loading="lazy">' for x in ph[:3])
    return f'<figure class="mood-strip"><div class="ms-row">{imgs}</div><figcaption>{E(s.get("mood_caption", ""))}</figcaption></figure>'


def draft_sections(s, base, dr, section_class):
    li = lambda xs: ''.join(f'<li>{E(x)}</li>' for x in xs)
    learn = ''.join(f'<li><span class="n">{i}</span><strong>{E(a)}</strong><small>{E(b)}</small></li>' for i, (a, b) in enumerate(dr['learn'], 1))
    scenes = ''.join(f'<li><strong>{E(a)}</strong><span>{E(b)}</span></li>' for a, b in dr['scenes'])
    aim = ''.join(f'<p class="aim-line"><span class="b"><span class="sr-only">受講前：</span>{E(a)}</span><span class="arrow" aria-hidden="true"> → </span><strong class="a"><span class="sr-only">受講後：</span>{E(b)}</strong></p>' for a, b in dr['aim'])
    return f'''<section class="{section_class()} lp-sec"><div class="wrap narrow">
  <h2>こんな迷いはありませんか？</h2>
  <ul class="pains">{li(dr['pains'])}</ul>
  {mood_strip(s)}
</div></section>
<section class="{section_class()} lp-sec lp-center"><div class="wrap narrow">
  <h2>{E(dr.get('why_head') or 'なぜ迷うのか')}</h2>
  <p class="lead">{E(dr['why_need'])}</p>
</div></section>
<section class="{section_class()} lp-sec"><div class="wrap">
  <h2>この講座で身につける流れ</h2>
  <ol class="lp-steps steps-diagram">{learn}</ol>
</div></section>
<section class="{section_class()} lp-sec"><div class="wrap">
  <h2>現場のこんな場面につなげる</h2>
  <ul class="benefits feature-cards">{scenes}</ul>
  {('<p class="note">' + E(dr['scope']) + '</p>') if dr.get('scope') else ''}
  <p class="note">※講座で目指す到達目標です。施術の効果を保証するものではありません。</p>
  {mid_cta(s, base)}
</div></section>
'''



def _bigrams(t):
    import re as _re
    t = _re.sub(r'[、。・：（）()／/→\s]', '', t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def uncovered_items(s):
    """講義・実技一覧のうち、時間順カリキュラムに含まれていない項目だけを返す（重複表示を避ける）。"""
    cur = s.get('curriculum') or {}
    blocks = cur.get('chapters', []) + cur.get('days', [])
    covered = _bigrams(' '.join(b['title'] + ' ' + ' '.join(b['items']) for b in blocks))
    import re as _re
    titles = []
    for bl in blocks:
        core = _re.sub(r'^(DAY ?\d+[｜：:]\s*)?(\d+．)?', '', bl['title'])
        core = _re.sub(r'（[^）]*）', '', core).split('：')[0].strip()
        if core: titles.append(core)
        titles.extend(it for it in bl['items'] if len(it) <= 14)
    out = []
    for x in s.get('lecture', []) + s.get('practice', []):
        g = _bigrams(x)
        by_title = any(core and all(p and p in x for p in core.split('・')) for core in titles)
        if g and not by_title and len(g & covered) / len(g) < 0.5 and x not in out:
            out.append(x)
    return out


def curriculum_html(s, flat=False):
    li = lambda xs: ''.join(f'<li>{E(x)}</li>' for x in xs)
    cur = s.get('curriculum')
    if not cur:
        return '<p class="ref-note">カリキュラム（講義と実技の順序）は確認中です。確定次第このページでご案内します。</p>'
    if flat and cur.get('days'):
        body = ''.join(f'<h5>{E(d["title"])}</h5><ol class="dots">{li(d["items"])}</ol>' for d in cur['days'])
    elif flat and cur.get('chapters'):
        body = ''.join(f'<h5>{E(c["title"])}</h5><ul class="dots">{li(c["items"])}</ul>' for c in cur['chapters'])
    elif flat and cur.get('blocks'):
        body = ''.join(f'<h5>{E(bk["title"])}</h5><p>{E(bk["summary"])}</p>' + ''.join(f'<h6>{E(c["title"])}</h6><ul class="dots">{li(c["items"])}</ul>' for c in bk['chapters']) for bk in cur['blocks'])
    elif cur.get('days'):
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
        notes += '<p class="ref-note">募集資料にもとづく予定のカリキュラムです。2027年の実施内容は確定後に更新します。' + ('時間配分は受講者の方に別途ご案内します' if s.get('status', 'before') != 'before' else '時間配分は受付開始時にご案内します') + '。</p>'
    if cur.get('plan'):
        notes += ('<p class="ref-note">カリキュラムは予定です。時間配分などに変更がある場合は、受付開始時にお知らせします。</p>' if s.get('status','before')=='before' else '')
    for k in ('source_note', 'extra'):
        if cur.get(k):
            notes += f'<p class="ref-note">{E(cur[k])}</p>'
    return body + notes


def resolved_faq(s):
    """FAQの開催情報は、概要・受講条件と同じデータから表示する。"""
    facts = {**s.get('outline', {}), 'condition': s['condition']}
    return [(q, a.format_map(facts)) for q, a in s.get('faq', [])]


def build_detail(s):
    base = '../../'
    section_class = section_classes()
    c = COPY[s['slug']]
    li = lambda xs: ''.join(f'<li>{E(x)}</li>' for x in xs)
    title = f'{s["name"]}｜ZERO式 2027 年間セミナー'
    _d = (DRAFT or CONFIRMED).get('courses', {}).get(s['slug'])
    desc = f'{s["name"]}（{s["date"]}・{s["place"]}）。{_d["desc"] if _d else c["promise"]}'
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
    price_main, _, price_note = price.partition('／') if 'OFF' in price else (price, '', '')
    price_note_html = f'<small class="price-note">{E(price_note)}</small>' if price_note else ''
    cur = s.get('curriculum') or {}

    dr = (DRAFT or CONFIRMED).get('courses', {}).get(s['slug'])
    head_html = BR(dr['headline']) if dr else E(c['promise'])
    desc_html = f'<p class="fv-desc">{BR(dr["desc"])}</p>' if dr else ''
    who = BR(dr['fv_target']) if dr and dr.get('fv_target') else BR(s['target'].replace('など、', 'など｜') + 'へ')
    cond = s['condition']
    if cond.startswith('なし'):
        cond_chip = ''
    elif cond.startswith('事前の受講条件なし') or '修了' in s['target']:
        m2 = re.search(r'\d日間とも参加できる方', cond)
        cond_chip = f'<li class="chip-cond">{m2.group(0)}</li>' if m2 else ''
    elif re.fullmatch(r'\d日間とも参加できる方', cond):
        cond_chip = f'<li class="chip-cond">{E(cond)}</li>'
    else:
        cond_chip = f'<li class="chip-cond">受講条件：{E(cond)}</li>'
    if can_apply(s):
        dl = o.get('deadline', '')
        dl_short = re.sub(r'（[^）]*）$', '', dl)
        state_html = f'<p class="fv-status"><span class="fv-dot is-open" aria-hidden="true"></span>受付中{("｜申込期限 " + E(dl_short)) if dl_short else ""}</p>'
    else:
        nxt = '受付開始は公式LINEでお知らせします' if st == 'before' else '次回のご案内は公式LINEでお知らせします'
        state_html = f'<p class="fv-status"><span class="fv-dot" aria-hidden="true"></span>{E(status(s)).replace("（", "｜").replace("）", "")}</p>'
    fv_line = E('｜'.join([s['date'], s['place'], s['format']]))
    cond_p = cond_chip.replace('<li class="chip-cond">', '<p class="fv-cond">').replace('</li>', '</p>')
    fv_cta = cta(s, base, short=True) if can_apply(s) else cta(s, base)
    out += f'''<main id="main">
<section class="{section_class()} lp-fv">
  <div class="lp-fv-bg" style="background-image:url('{base}{quote(s['image'])}')" role="img" aria-label="{E(s['image_alt'])}"></div>
  <div class="lp-fv-grad" aria-hidden="true"></div>
  <div class="wrap fv-wrap">
    <div class="fv-core">
      <p class="fv-who">{who}</p>
      <h1><span class="fv-name">{E(s['name']).replace('式-', '式-<wbr>').replace(' ', ' <wbr>')}</span><span class="fv-head">{head_html}</span></h1>{('<p class="fv-get"><span class="fv-get-l">受講後に目指す姿</span>' + E(dr['aim'][0][1]) + '</p>') if dr and dr.get('aim') else ''}
    </div>
    <div class="fv-facts">
      <p class="fv-line">{fv_line}</p>{cond_p}
      {state_html}
      <p class="fv-price">{E(price_main.split('。')[0])}{('<small>' + E('。'.join(price_main.split('。')[1:]).strip('。')) + '</small>') if '。' in price_main.rstrip('。') else ''}</p>
      <p class="fv-member"><span class="mb-badge">MEMBERS会員15％OFF</span>{'' if s['slug'] == 'hands' else '<span class="mb-badge">再受講35％OFF</span>'}{'<span class="fvm-sum">再受講は2026年の受講者</span>' if "再受講35" in price else ''}</p>
      <div class="btns fv-cta">{fv_cta}</div>
    </div>
  </div>
</section>
'''
    steps = ''.join(f'<li><span class="n">{i}</span><strong>{E(a)}</strong><small>{E(b)}</small></li>' for i, (a, b) in enumerate(c['steps'], 1))
    ben = ''.join(f'<li><strong>{E(a)}</strong><span>{E(b)}</span></li>' for a, b in c['benefits'])
    if not dr:
      out += f'''<section class="{section_class()} lp-sec"><div class="wrap fade">
  <h2>できるようになること</h2>
  <ul class="benefits feature-cards">{ben}</ul>
  <p class="note">※講座で扱う範囲を示すものです。施術の効果を保証するものではありません。</p>
  <h3 class="h-cur">評価→整える→再評価</h3>
  <ol class="lp-steps steps-diagram">{steps}</ol>
  {mid_cta(s, base)}
</div></section>
'''
    lec, prac = s.get('lecture', []), s.get('practice', [])
    summary = ''
    if lec or prac:
        summary = (f'<div class="two-col"><div><h3>講義</h3><ul class="dots">{li(lec[:3])}</ul></div>'
                   f'<div><h3>実技</h3><ul class="dots">{li(prac[:3])}</ul></div></div>')
    full = ''
    if cur.get('reference'):
        summary += '<p class="ref-note">募集資料にもとづく予定の内容です。2027年の内容は確定後に更新します。</p>'
    if cur.get('plan'):
        summary += '<p class="ref-note">2027年の予定にもとづく内容です。</p>'
    full += '<h4>カリキュラム（時間順）</h4>' + curriculum_html(s, flat=True)
    extra_items = cur.get('also', [])  # 講義・実技一覧のうち時間順カリキュラムにない項目（講座ごとに確認して選んだもの）
    if extra_items:
        full += f'<h4>このほかに扱う内容</h4><p class="ref-note">時間帯は当日の進行に合わせます。</p><ul class="dots">{li(extra_items)}</ul>'
    if s.get('goals'):
        full += f'<h4 id="goals">学習目標</h4><ul class="checks">{li(s["goals"])}</ul>'
    history = ''
    if s.get('past'):
        history = ('<details class="fold"><summary>これまでの開催</summary><p>' + E(s['past']) +
                   '</p><small>上記は2027年の募集内容とは異なります。今回の条件は開催概要をご確認ください。</small></details>')
    if dr and dr.get('overview'):
        summary = f'<ul class="checks overview">{li(dr["overview"])}</ul>' + (f'<p class="ref-note">{E(dr["overview_note"])}</p>' if dr.get('overview_note') else '') + ''.join(p for p in [('<p class="ref-note">募集資料にもとづく予定の内容です。2027年の内容は確定後に更新します。</p>' if cur.get('reference') else ''), ('<p class="ref-note">2027年の予定にもとづく内容です。</p>' if cur.get('plan') else '')])
    content_block = lambda: f'''<section id="content" class="{section_class()} lp-sec"><div class="wrap fade">
  <h2>講座の中身</h2>
  {summary}
  <details id="curriculum" class="fold"><summary>詳しいカリキュラムを見る</summary>{full}</details>
  <details id="diff" class="fold"><summary>ほかのZERO式講座との違い</summary><p>{E(s['diff'])}</p></details>
  {history}
</div></section>
<section id="for-you" class="{section_class()} lp-sec"><div class="wrap narrow fade">
  <h2>こんな方に向いています</h2>
  <ul class="checks">{li(s["for_whom"])}</ul>
  <ul class="chips chips-cond"><li>対象：{E(s["target"])}</li><li>受講条件：{E(s["condition"])}</li></ul>
</div></section>
'''
    certs = '、'.join(x.split('（')[0] for x in INS['certs_private'])
    wh = dr.get('why_haraguchi') if dr else None
    wh_html = ''.join(f'<p>{E(x)}</p>' for x in (wh if isinstance(wh, list) else [wh])) if wh else f'<p>{E(c["why"])}</p>'
    instructor_block = lambda: f'''<section id="instructor" class="{section_class()} lp-sec"><div class="wrap narrow intro fade">
  <img src="{base}{INS['photo']}" alt="{E(INS['photo_alt'])}" width="440" height="587" loading="lazy">
  <div>
    <h2>{'なぜ、この講座を作ったか' if wh else '講師紹介'}</h2>
    {wh_html}
    {('<p class="practice-value"><strong>実技で大切にしていること</strong><br>' + BR(dr['practice_value']) + '</p>') if dr and dr.get('practice_value') else ''}
    <p class="name">{E(INS['name'])}</p>
    <p class="role">{E(' ／ '.join(INS['titles']))}<br>{E(INS['job'])}</p>
    <p class="lp-sub">民間資格：{E(certs)}。<a href="{base}#instructor">詳しいプロフィール</a></p>
  </div>
</div></section>
'''
    rows = ''.join(f'<tr><th scope="row">{lbl}</th><td>{ov(s, k)}</td></tr>' for k, lbl in OUTLINE_ROWS if k not in ('price', 'payment', 'cancel'))
    fold_rows = ''.join(f'<tr><th scope="row">{lbl}</th><td>{ov(s, k)}</td></tr>' for k, lbl in OUTLINE_ROWS if k in ('payment', 'cancel'))
    retake_html = '<p class="members-inline">この講座は再受講割引の対象外です。</p>' if s['slug'] == 'hands' else '' if '再受講35' in price else ('<p class="members-inline"><span class="mb-badge">再受講35％OFF</span>以前にこの講座を受講された方は' + ('通常受講料・セット価格とも' if 'セット' in price else '') + '再受講35％OFF（MEMBERS会員は合計50％OFF）。</p>')
    outline_block = lambda: f'''<section id="outline" class="{section_class()} lp-sec"><div class="wrap narrow">
  <h2>受講料と開催概要</h2>
  <div class="price-box"><p>受講料</p><p class="offer-price">{E(price_main) if price_main else ov(s, "price")}</p>{price_note_html}<p class="members-inline"><span class="mb-badge">MEMBERS会員15％OFF</span>ZERO MEMBERS有料会員は、{"通常受講料・セット価格とも" if "セット" in price else "通常受講料の"}15％OFF。<a href="{base}#members">会員特典について</a></p>{retake_html}</div>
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
    if dr:
        # 原口さんの型（2026-12-08）：FV→〇〇とは？→悩み→なぜ作ったのか→だから→学べること→学んだ先に手に入るもの→おすすめ→講師紹介・申込案内・FAQ
        li2 = lambda xs: ''.join(f'<li>{E(x)}</li>' for x in xs)
        learn = ''.join(f'<li><span class="n">{i}</span><strong>{E(a)}</strong><small>{E(b)}</small></li>' for i, (a, b) in enumerate(dr['learn'], 1))
        scenes = ''.join(f'<li><strong>{E(a)}</strong><span>{E(b)}</span></li>' for a, b in dr['scenes'])
        aim = ''.join(f'<p class="aim-line"><span class="b"><span class="sr-only">受講前：</span>{E(a)}</span><span class="arrow" aria-hidden="true"> → </span><strong class="a"><span class="sr-only">受講後：</span>{E(b)}</strong></p>' for a, b in dr['aim'])
        short = re.sub(r'^ZERO式-', '', s['name'])
        pv = ('<p class="practice-value"><strong>実技で大切にしていること</strong><br>' + BR(dr['practice_value']) + '</p>') if dr.get('practice_value') else ''
        out += f'''<section class="{section_class()} lp-sec lp-center"><div class="wrap narrow">
  <h2>{E(short)}とは？</h2>
  <p class="lead">{E(dr['desc'])}</p>
  {mood_strip(s)}
</div></section>
<section class="{section_class()} lp-sec"><div class="wrap narrow">
  <h2>こんな悩みはありませんか？</h2>
  <ul class="pains">{li2(dr['pains'])}</ul>
</div></section>
<section id="why" class="{section_class()} lp-sec"><div class="wrap narrow intro fade">
  <img src="{base}{INS['photo']}" alt="{E(INS['photo_alt'])}" width="440" height="587" loading="lazy">
  <div>
    <h2>なぜ、この講座を作ったのか</h2>
    {wh_html}
    <p class="name">{E(INS['name'])}</p>
  </div>
</div></section>
<section class="{section_class()} lp-sec lp-center"><div class="wrap narrow">
  <h2>{E(dr.get('why_head') or 'だから、この流れで学びます')}</h2>
  <p class="lead">{E(dr['why_need'])}</p>
</div></section>
<section id="content" class="{section_class()} lp-sec"><div class="wrap fade">
  <h2>学べること</h2>
  <ol class="lp-steps steps-diagram">{learn}</ol>
  <h3 class="h-cur">講座で扱う内容</h3>
  {summary}
  {pv}
  <details id="curriculum" class="fold"><summary>詳しいカリキュラムを見る</summary>{full}</details>
  <details id="diff" class="fold"><summary>ほかのZERO式講座との違い</summary><p>{E(s['diff'])}</p></details>
  {history}
</div></section>
<section class="{section_class()} lp-sec"><div class="wrap">
  <h2>学んだ先に手に入るもの</h2>
  {aim}
  <ul class="benefits feature-cards">{scenes}</ul>
  {('<p class="note">' + E(dr['scope']) + '</p>') if dr.get('scope') else ''}
  <p class="note">※講座で目指す到達目標です。施術の効果を保証するものではありません。</p>
  {mid_cta(s, base)}
</div></section>
<section id="for-you" class="{section_class()} lp-sec"><div class="wrap narrow fade">
  <h2>こんな方におすすめです</h2>
  <ul class="checks">{li2(s["for_whom"])}</ul>
  <ul class="chips chips-cond"><li>対象：{E(s["target"])}</li><li>受講条件：{E(s["condition"])}</li></ul>
</div></section>
<section id="instructor" class="{section_class()} lp-sec"><div class="wrap narrow">
  <h2>講師紹介</h2>
  <p class="name">{E(INS['name'])}</p>
  <p class="role">{E(' ／ '.join(INS['titles']))}<br>{E(INS['job'])}</p>
  <p class="lp-sub">民間資格：{E(certs)}。<a href="{base}#instructor">詳しいプロフィール</a></p>
</div></section>
'''
        out += outline_block()
    else:
        out += content_block() + instructor_block() + outline_block()
    if s.get('faq'):
        fq = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in resolved_faq(s))
        out += f'''<section id="faq" class="{section_class()} lp-sec faq"><div class="wrap narrow">
  <h2>よくある質問</h2>
  {fq}
</div></section>
'''
    rel = [BY[x] for x in s.get('related', []) if x in BY and x != s['slug']][:3]
    rl = ''
    for x in rel:
        note = related_note(s['slug'], x['slug'])
        rl += f'<a href="{base}seminars/{x["slug"]}/"><small>{E(x["date"])}{("｜" + note) if note else ""}</small>{E(x["name"])}</a>'
    tail = '' if can_apply(s) else ('受付開始のご案内を公式LINEでお届けします。' if st == 'before' else '次回のご案内を公式LINEでお届けします。')
    out += f'''<section class="{section_class()} lp-sec lp-center lp-final"><div class="wrap narrow">
  {('<h2>' + E(dr['closing'][0]) + '</h2>') if dr else ('<h2>' + E(c['promise']) + '</h2>')}
  <p class="lead">{E(s['date'])}｜{E(s['place'])}｜{E(s['format'])}<br>受講料：{E(fee_short(s))}<br>{E(status(s))}{("<br>" + BR(tail)) if tail else ""}</p>
  <div class="btns">{cta_main}<a class="btn" href="{base}#schedule">年間スケジュールを見る</a></div>
</div>
<div class="wrap" style="margin-top:48px;text-align:left"><h3>関連する講座</h3><div class="related">{rl}</div>
<p class="photo-note">写真：{E(s.get('photo_caption', '過去のセミナーの様子'))}</p></div>
</section>
</main>
'''
    sticky_right = cta(s, base, short=True) if can_apply(s) else line_button(base, 'LINE受付案内' if st == 'before' else 'LINE次回案内')
    out += foot(base, f'<a class="btn" href="{base}#schedule">年間日程</a>{sticky_right}')
    d = os.path.join(OUT, 'seminars', s['slug'])
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write('\n'.join(line.rstrip() for line in out.split('\n')))


TERMS = [
    ('第1条（適用）', ['本規約は、ZERO（以下「主催者」）が開催するZERO式 2027 年間セミナー（以下「講座」）の受講に関する条件を定めるものです。', '講座に申し込んだ方（以下「受講者」）は、本規約に同意したものとみなします。']),
    ('第2条（申込と成立）', ['申込は、各講座ページに掲載する申込フォーム（Googleフォーム）から行います。', '受講契約は、主催者が受講料の入金を確認した時点で成立します（分割払いの場合は、初回分の入金を確認した時点）。', '定員に達した場合は、受付を締め切ることがあります。']),
    ('第3条（受講料）', ['受講料は各講座ページに記載の金額（税込）です。', 'お支払いは、銀行振込またはクレジットカードです。お支払い方法は、申込後にメールでご案内します。', '分割払い（銀行振込のみ）の場合は、25日ごとにお振り込みいただき、開催日までにお支払いを完了してください。', '振込手数料は受講者の負担です。', '合宿の宿泊・食事・交通費は受講料に含みません。']),
    ('第4条（キャンセルと返金）', ['受講者の都合によるキャンセルは、次のとおり返金します。', '開催日の31日前まで：受講料の全額（振込手数料を除く）', '開催日の30日前〜8日前：受講料の50%', '開催日の7日前〜当日、および連絡のない欠席：返金なし', 'キャンセルの連絡は、公式LINEにお願いします。連絡を受けた日を基準に計算します。', '分割払いの途中でキャンセルした場合、返金額は、上記の割合で計算した額と、すでにお支払いいただいた額のうち、少ないほうとします。キャンセル後の残りのお支払いは不要です。', '返金は、キャンセルの連絡を受けてから30日以内に振込で行います。']),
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
    d = os.path.join(OUT, 'terms')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(out)


if __name__ == '__main__':
    build_terms()
    build_index()
    for s in SEMS:
        build_detail(s)
    print('built: index.html +', len(SEMS), 'detail pages')
