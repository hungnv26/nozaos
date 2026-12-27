#!/usr/bin/env python3
"""Writes the private statistics page for the sites on this server.

It reads the access logs that the front Caddy keeps (JSON, one request a
line, older parts gzipped), adds what is new to a small state file, and
writes one HTML page with every site on it. Run every hour by
nozaos-stats.timer.

    make_stats.py [--logs DIR] [--state FILE] [--out FILE]

What the page counts:
  visitor    an address that loaded a page and at least one of the page's
             files (style, script, picture) on that day, with a browser's
             name. Scanners and bots that fetch only the page are left out.
  download   a request for a download file (.iso, .apk); "completed" when
             one address has received the whole file, in one go or in parts.
             Whole files fetched by tools and crawlers are counted apart.
  chat user  an address that opened the chat's live connection that day.

Addresses are stored only as a salted hash, and only for KEEP_DAYS days.
"""
import collections
import datetime
import glob
import gzip
import hashlib
import html
import json
import os
import re
import secrets
import sys
import zoneinfo

LOGS = '/var/lib/docker/volumes/blml_caddy_data/_data'
STATE = '/opt/nozaos/stats/state.json'
OUT = '/opt/nozaos/site/stats/index.html'
TZ = zoneinfo.ZoneInfo('Australia/Sydney')
TZ_NAME = 'Sydney time'
KEEP_DAYS = 45      # how long hashed addresses are kept, for "last 30 days"
SHOW_DAYS = 30

# name, what it is, log files (glob in LOGS), download extension, has a chat
SITES = [
    ('nozaos.com', 'The NozaOS website and its installer ISOs', 'nozaos-access*.log*', '.iso', False),
    ('blml.app', 'The BLML homepage', 'blml-site-access*.log*', None, False),
    ('chat.blml.app', 'The BLML chat app, its web pages and the Android app download', 'access*.log*', '.apk', True),
]

BOT = re.compile(r'bot|crawl|spider|slurp|curl|wget|python|headless|scan|monitor|go-http|zgrab|censys|'
                 r'facebookexternalhit|preview|lighthouse|uptime|scrapy|java/|axios|node-fetch|libwww|'
                 r'httpclient|http-client|okhttp|palo alto|expanse|semrush|ahrefs|dataprovider|l9explore', re.I)
ASSET = re.compile(r'\.(css|js|png|jpe?g|webp|svg|woff2?|ico|mp4|gif)$', re.I)
HOST = re.compile(r'^[a-z0-9.-]{1,80}$')

P_PAGE, P_ASSET, P_BOT, P_CHAT = 1, 2, 4, 8


def args():
    a = sys.argv[1:]
    get = lambda flag, default: a[a.index(flag) + 1] if flag in a else default
    return get('--logs', LOGS), get('--state', STATE), get('--out', OUT)


def read_log(path):
    opener = gzip.open if path.endswith('.gz') else open
    try:
        with opener(path, 'rt', errors='replace') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and 'request' in r and 'status' in r:
                    yield r
    except OSError:
        return


def header(headers, name):
    v = (headers or {}).get(name)
    return v[0] if v else ''


def new_day():
    return {'ips': {}, 'botpages': 0, 'pages': {}, 'refs': {}, 'dl_req': {}, 'dl_done': {}, 'chat': 0,
            'frozen': None}


def update(site, state, logs_dir, salt):
    name, _, pattern, dl_ext, _ = site
    s = state['sites'].setdefault(name, {'last_ts': 0, 'days': {}, 'dl': {}})
    last = s['last_ts']
    newest = last
    for path in sorted(glob.glob(os.path.join(logs_dir, pattern))):
        for r in read_log(path):
            ts = r.get('ts', 0)
            if ts <= last:
                continue
            newest = max(newest, ts)
            q = r['request']
            if q.get('method') != 'GET':
                continue
            p = q.get('uri', '/').split('?')[0]
            if p.startswith('/stats'):
                continue
            status = r['status']
            day = datetime.datetime.fromtimestamp(ts, TZ).strftime('%Y-%m-%d')
            d = s['days'].setdefault(day, new_day())
            if d.get('frozen'):
                continue
            ip = q.get('client_ip') or q.get('remote_ip') or ''
            h = hashlib.sha256((salt + ip).encode()).hexdigest()[:12]
            ua = header(q.get('headers'), 'User-Agent')
            is_bot = (not ua) or bool(BOT.search(ua))
            rec = d['ips'].setdefault(h, [0, 0])     # flags, page views
            if is_bot:
                rec[0] |= P_BOT

            if status == 101:
                rec[0] |= P_CHAT
                continue

            if dl_ext and p.lower().endswith(dl_ext) and status in (200, 206):
                fname = p.lstrip('/')
                d['dl_req'][fname] = d['dl_req'].get(fname, 0) + 1
                rh = r.get('resp_headers') or {}
                total = 0
                cr = header(rh, 'Content-Range')
                if '/' in cr and cr.rsplit('/', 1)[1].isdigit():
                    total = int(cr.rsplit('/', 1)[1])
                elif status == 200 and header(rh, 'Content-Length').isdigit():
                    total = int(header(rh, 'Content-Length'))
                f = s['dl'].setdefault(fname, {'size': 0, 'got': {}})
                f['size'] = max(f['size'], total)
                if f['size'] > 0:
                    # Tools and crawlers (curl, GPTBot) fetch whole files too:
                    # they are counted apart from people's browsers.
                    who = 'b' + h if is_bot else h
                    box = d.setdefault('dl_bot', {}) if is_bot else d['dl_done']
                    need = f['size'] * 0.98
                    before = f['got'].get(who, 0)
                    after = before + r.get('size', 0)
                    f['got'][who] = after
                    done = int(after // need) - int(before // need)
                    if done > 0:
                        box[fname] = box.get(fname, 0) + done
                continue

            last_part = p.rsplit('/', 1)[-1]
            ctype = header(r.get('resp_headers'), 'Content-Type')
            is_page = (status == 200 and ctype.startswith('text/html')) or \
                      (status == 304 and (p.endswith('/') or p.endswith('.html') or '.' not in last_part))
            if is_page:
                if is_bot:
                    d['botpages'] += 1
                else:
                    rec[0] |= P_PAGE
                    rec[1] += 1
                    key = p[:80]
                    d['pages'][key] = d['pages'].get(key, 0) + 1
                    ref = header(q.get('headers'), 'Referer')
                    m = re.match(r'https?://([^/:]+)', ref)
                    if m:
                        host = m.group(1).lower()
                        if HOST.match(host) and not host.endswith(name) and not host.endswith('blml.app'):
                            d['refs'][host] = d['refs'].get(host, 0) + 1
            elif status in (200, 304) and ASSET.search(p):
                rec[0] |= P_ASSET
    s['last_ts'] = newest

    # Days older than KEEP_DAYS lose their hashed addresses and keep counts.
    today = datetime.datetime.now(TZ).date()
    for day, d in s['days'].items():
        age = (today - datetime.date.fromisoformat(day)).days
        if age > KEEP_DAYS and not d.get('frozen'):
            d['frozen'] = day_numbers(d)
            d['ips'] = {}
    # Download progress of addresses is only needed while a download can go on.
    for f in s['dl'].values():
        if len(f['got']) > 20000:
            f['got'] = {}
    return s


def human(rec):
    return rec[0] & P_PAGE and rec[0] & P_ASSET and not rec[0] & P_BOT


def day_numbers(d):
    if d.get('frozen'):
        return d['frozen']
    humans = [r for r in d['ips'].values() if human(r)]
    return {'visitors': len(humans),
            'views': sum(r[1] for r in humans),
            'botpages': d['botpages'] + sum(r[1] for r in d['ips'].values() if r[0] & P_PAGE and not human(r)),
            'chat': sum(1 for r in d['ips'].values() if r[0] & P_CHAT),
            'dl_req': sum(d['dl_req'].values()),
            'dl_done': sum(d['dl_done'].values())}


# ---------------------------------------------------------------- the page

def n(x):
    return format(x, ',')


def nice_step(top):
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000, 10000, 20000, 50000):
        if top / step <= 4:
            return step
    return 100000


def chart(days, numbers, key, what):
    """Columns, one a day. Single series, so no legend: the heading says it."""
    W, H, left, right, top, bottom = 920, 220, 44, 12, 14, 30
    pw, ph = W - left - right, H - top - bottom
    vals = [numbers[d][key] for d in days]
    step = nice_step(max(vals + [1]))
    ymax = step * max(1, -(-max(vals + [1]) // step))
    band = pw / len(days)
    bw = min(20, band - 2)
    o = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s per day, last %d days. '
         'The table below has the same numbers.">' % (W, H, html.escape(what), len(days))]
    y = 0
    while y <= ymax:
        yy = top + ph - ph * y / ymax
        o.append('<line class="grid" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (left, W - right, yy, yy))
        o.append('<text class="tick" x="%d" y="%.1f" text-anchor="end">%s</text>' % (left - 8, yy + 4, n(y)))
        y += step
    for i, d in enumerate(days):
        v = vals[i]
        x = left + band * i + (band - bw) / 2
        date = datetime.date.fromisoformat(d)
        label = '%s %d %s' % (date.strftime('%a'), date.day, date.strftime('%b'))
        if v > 0:
            bh = max(2, ph * v / ymax)
            r = min(4, bh / 2, bw / 2)
            yt = top + ph - bh
            o.append('<path class="bar" d="M%.1f %.1fV%.1fQ%.1f %.1f %.1f %.1fH%.1fQ%.1f %.1f %.1f %.1fV%.1fZ"/>' % (
                x, top + ph, yt + r, x, yt, x + r, yt, x + bw - r, x + bw, yt, x + bw, yt + r, top + ph))
        o.append('<rect class="hit" x="%.1f" y="%d" width="%.1f" height="%d" data-tip="%s: %s %s"/>' % (
            left + band * i, top, band, ph, html.escape(label), n(v), html.escape(what.lower())))
        if date.weekday() == 0 or i == len(days) - 1:
            o.append('<text class="tick" x="%.1f" y="%d" text-anchor="middle">%d %s</text>' % (
                x + bw / 2, H - 10, date.day, date.strftime('%b')))
    o.append('<line class="axis" x1="%d" x2="%d" y1="%d" y2="%d"/>' % (left, W - right, top + ph, top + ph))
    o.append('</svg>')
    return ''.join(o)


def top_table(title, counter, first, limit=10):
    rows = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
    if not rows:
        return '<div class="card"><h3>%s</h3><p class="none">Nothing yet.</p></div>' % title
    body = ''.join('<tr><td>%s</td><td class="num">%s</td></tr>' % (html.escape(k), n(v)) for k, v in rows)
    return '<div class="card"><h3>%s</h3><table><thead><tr><th>%s</th><th class="num">Page loads</th></tr></thead>' \
           '<tbody>%s</tbody></table></div>' % (title, first, body)


def section(site, s):
    name, about, _, dl_ext, has_chat = site
    today = datetime.datetime.now(TZ).date()
    days = [(today - datetime.timedelta(days=i)).isoformat() for i in range(SHOW_DAYS - 1, -1, -1)]
    numbers = {d: day_numbers(s['days'].get(d) or new_day()) for d in days}
    first_day = min(s['days']) if s['days'] else None

    def distinct(k, test):
        seen = set()
        for d in days[-k:]:
            seen.update(h for h, r in (s['days'].get(d) or {'ips': {}})['ips'].items() if test(r))
        return len(seen)

    def total(key, k=None):
        return sum(numbers[d][key] for d in (days[-k:] if k else days))

    tiles = [('Visitors today', numbers[days[-1]]['visitors']),
             ('Visitors, last 7 days', distinct(7, human)),
             ('Visitors, last 30 days', distinct(30, human))]
    if dl_ext:
        tiles += [('Downloads completed, last 7 days', total('dl_done', 7)),
                  ('Downloads completed, last 30 days', total('dl_done'))]
    if has_chat:
        tiles += [('Chat users, last 7 days', distinct(7, lambda r: r[0] & P_CHAT))]

    o = ['<section><h2>%s</h2><p class="about">%s.' % (html.escape(name), html.escape(about))]
    if first_day:
        f = datetime.date.fromisoformat(first_day)
        o.append(' Counted since %d %s %d.' % (f.day, f.strftime('%B'), f.year))
    else:
        o.append(' No visits recorded yet.')
    o.append('</p><div class="tiles">')
    for label, value in tiles:
        o.append('<div class="tile"><div class="label">%s</div><div class="value">%s</div></div>' % (label, n(value)))
    o.append('</div>')

    o.append('<div class="card"><h3>Visitors per day</h3>%s</div>' % chart(days, numbers, 'visitors', 'Visitors'))

    heads = ['Day', 'Visitors', 'Page views', 'Page loads by bots']
    keys = ['visitors', 'views', 'botpages']
    if has_chat:
        heads.append('Chat users')
        keys.append('chat')
    if dl_ext:
        heads += ['Download requests', 'Downloads completed']
        keys += ['dl_req', 'dl_done']
    rows = []
    for d in reversed(days):
        date = datetime.date.fromisoformat(d)
        rows.append('<tr><td>%s %d %s</td>%s</tr>' % (
            date.strftime('%a'), date.day, date.strftime('%b'),
            ''.join('<td class="num">%s</td>' % n(numbers[d][k]) for k in keys)))
    table = '<table><thead><tr><th>%s</th>%s</tr></thead><tbody>%s</tbody></table>' % (
        heads[0], ''.join('<th class="num">%s</th>' % h for h in heads[1:]), ''.join(rows))
    o.append('<details class="card" open><summary>Day by day, last %d days</summary>'
             '<div class="scroll">%s</div></details>' % (SHOW_DAYS, table))

    if dl_ext:
        req, done, bots = collections.Counter(), collections.Counter(), collections.Counter()
        for d in s['days'].values():
            req.update(d.get('dl_req') or {})
            done.update(d.get('dl_done') or {})
            bots.update(d.get('dl_bot') or {})
        rows = ''.join('<tr><td>%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
            html.escape(f), n(req[f]), n(done[f]), n(bots[f])) for f in sorted(req, reverse=True))
        if rows:
            o.append('<div class="card"><h3>Downloads by file, since counting began</h3><div class="scroll"><table>'
                     '<thead><tr><th>File</th><th class="num">Requests</th><th class="num">Completed in a browser</th>'
                     '<th class="num">Completed by tools and crawlers</th></tr>'
                     '</thead><tbody>%s</tbody></table></div></div>' % rows)

    refs, pages = collections.Counter(), collections.Counter()
    for d in days:
        day = s['days'].get(d) or {}
        refs.update(day.get('refs') or {})
        pages.update(day.get('pages') or {})
    o.append('<div class="two">%s%s</div></section>' % (
        top_table('Where visitors came from, last 30 days', refs, 'Linking site'),
        top_table('Most opened pages, last 30 days', pages, 'Page')))
    return ''.join(o)


CSS = '''
:root{color-scheme:light;--page:#f4f5f7;--surface:#fff;--line:#e4e6ea;--grid:#ececec;--text:#191919;
--text2:#666;--series:#257de0}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--page:#111;--surface:#191919;--line:#2c2c2c;
--grid:#2a2a2a;--text:#efefef;--text2:#9c9c9c;--series:#338ced}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--text);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1000px;margin:0 auto;padding:28px 18px 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:20px;margin:44px 0 2px}h3,summary{font-size:15px;font-weight:600;margin:0 0 10px}
summary{cursor:pointer}
.about,.note,.none{color:var(--text2);margin:0 0 14px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:10px}
.tile,.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:14px 16px}
.card{margin-bottom:10px}
.tile .label{color:var(--text2);font-size:13px}.tile .value{font-size:26px;font-weight:600;line-height:1.3}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}.two .card{margin:0}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--line);white-space:nowrap}
th{color:var(--text2);font-weight:500;font-size:13px}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;padding-right:0;padding-left:10px}
.two td:first-child{white-space:normal;word-break:break-all}
tbody tr:last-child td{border-bottom:0}
.scroll{overflow-x:auto}
.chart{display:block;width:100%;height:auto}
.chart .grid{stroke:var(--grid);stroke-width:1}.chart .axis{stroke:var(--line);stroke-width:1}
.chart .tick{fill:var(--text2);font-size:11px}.chart .bar{fill:var(--series)}
.chart .hit{fill:transparent}.chart .hit:hover{fill:var(--text);fill-opacity:.06}
#tip{position:fixed;pointer-events:none;background:var(--text);color:var(--surface);font-size:13px;padding:5px 9px;
border-radius:6px;display:none;white-space:nowrap;z-index:5}
'''

JS = '''
var tip=document.getElementById('tip');
document.querySelectorAll('.hit').forEach(function(r){
  r.addEventListener('mousemove',function(e){tip.textContent=r.dataset.tip;tip.style.display='block';
    var x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8);tip.style.left=x+'px';tip.style.top=(e.clientY-34)+'px';});
  r.addEventListener('mouseleave',function(){tip.style.display='none';});
});
'''


def page(state):
    now = datetime.datetime.now(TZ)
    body = ''.join(section(site, state['sites'][site[0]]) for site in SITES)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,nofollow"><title>Site statistics</title><style>%s</style></head>'
            '<body><main><h1>Site statistics</h1>'
            '<p class="note">Updated %s, %s. Refreshed every hour; days are in %s.</p>%s'
            '<h2>How these are counted</h2><p class="note">A visitor is an address that opened a page and loaded '
            'the page\'s own files with a browser, counted once a day; scanners and bots that fetch only the page '
            'are listed apart. Your own visits are included. A download is completed when one address has received '
            'the whole file, in one go or in parts; the tiles and the daily table count those made in a browser, '
            'and the table by file also shows whole files fetched by tools and crawlers such as curl or GPTBot. A chat user is an address that opened the chat\'s live '
            'connection. Several people behind one address count as one, and one person on two networks as two.</p>'
            '</main><div id="tip"></div><script>%s</script></body></html>') % (
        CSS, '%d %s %d' % (now.day, now.strftime('%B'), now.year), now.strftime('%H:%M'), TZ_NAME, body, JS)


def main():
    logs_dir, state_path, out_path = args()
    try:
        with open(state_path) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    state.setdefault('salt', secrets.token_hex(16))
    state.setdefault('sites', {})
    for site in SITES:
        update(site, state, logs_dir, state['salt'])
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    tmp = state_path + '.tmp'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(state, f, separators=(',', ':'))
    os.replace(tmp, state_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp = out_path + '.tmp'
    with open(tmp, 'w') as f:
        f.write(page(state))
    os.chmod(tmp, 0o644)
    os.replace(tmp, out_path)


if __name__ == '__main__':
    main()
