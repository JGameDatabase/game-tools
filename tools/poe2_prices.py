# -*- coding: utf-8 -*-
# 抓 poe2db 的 24 小時成交價，寫成 poe2_prices.json 給 poe2_runes.html 讀。
# 由 .github/workflows/poe2-prices.yml 定時執行；也可以在自己電腦跑：python tools/poe2_prices.py
# 只用內建模組。抓到的筆數太少(被擋或網站改版)就不寫檔，保留上一份。
import re, html, sys, json, time, urllib.request, datetime

CATS = ['Currency', 'Fragments', 'Ritual', 'Essences', 'Breach', 'Delirium', 'Expedition', 'Runes',
        'Soul_Cores', 'Idols', 'Uncut_Gems', 'Abyss', 'Gems', 'Atziris_Temple', 'Conquerors']
OUT = sys.argv[1] if len(sys.argv) > 1 else 'poe2_prices.json'
MIN_ROWS = 250          # 2026-12-25 實測 15 個分類共 419 筆；低於這個數當作失敗
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'


def norm(s):            # 名稱比對用：去掉空白和括號(網頁那邊用同一套)
    return re.sub(r'[\s（）()]', '', s)


def fetch(cat):
    req = urllib.request.Request('https://poe2db.tw/tw/Economy_' + cat, headers={'User-Agent': UA, 'Accept-Language': 'zh-TW'})
    return urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'replace')


rows, bad = {}, []
for c in CATS:
    try:
        h = fetch(c)
    except Exception as e:
        bad.append(c); print(c, '失敗', repr(e)[:120]); continue
    n = 0
    for tr in re.findall(r'<tr>(.*?)</tr>', h, flags=re.S):
        td = re.findall(r'<td>(.*?)</td>', tr, flags=re.S)
        if len(td) < 4:
            continue
        name = html.unescape(re.sub(r'<[^>]+>', '', td[0])).replace('Wiki', '').strip()
        m = re.search(r'([\d.,]+)\s*<a href="Economy_([a-z\-]+)">.*?</i>\s*([\d.,]+)\s*<a href="Economy_([a-z\-]+)"', td[1], flags=re.S)
        if not m:
            continue
        a, ca, b = float(m[1].replace(',', '')), m[2], float(m[3].replace(',', ''))
        vol = html.unescape(re.sub(r'<[^>]+>', '', td[3])).strip()
        if ca in ('exalted', 'chaos', 'divine') and b:
            rows[norm(name)] = [round(a / b, 6), ca, vol]      # 1 個的價格、幣別、24 小時成交筆數
            n += 1
    print(c, n)
    time.sleep(1.5)

print('合計', len(rows), '筆，失敗的分類', bad)
if len(rows) < MIN_ROWS:
    print('筆數太少，不寫檔(保留上一份)'); sys.exit(1)
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))   # 台灣時間
json.dump({'t': now.strftime('%Y-%m-%d %H:%M'), 'n': len(rows), 'e': rows},
          open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print('已寫', OUT, now.strftime('%Y-%m-%d %H:%M'))
