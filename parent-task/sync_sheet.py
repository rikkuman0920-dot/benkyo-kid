"""親の Google スプレッドシート（Apps Script）と、分析のデータをやりとりする（標準ライブラリだけ）。

環境変数：
    BENKYO_GAS_URL   … Apps Script のウェブアプリの URL（https://script.google.com/macros/s/…/exec）
    BENKYO_APP_TOKEN … 合言葉

使い方：
    python sync_sheet.py pull --out <フォルダー>   … 記録と、まだ見ていない手書きの画像を取ってくる
    python sync_sheet.py push --in <result.json>  … 分析の結果を書きもどす
    python sync_sheet.py import-state --in <記録.json> … 前の版（claude.ai）の記録を、2台の同期のシートに入れる（親の PC で1回だけ）
"""
import argparse
import base64
import datetime
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")


def cfg():
    url, token = os.environ.get("BENKYO_GAS_URL", ""), os.environ.get("BENKYO_APP_TOKEN", "")
    if not url.startswith("https://script.google.com/") or not token:
        print("BENKYO_GAS_URL と BENKYO_APP_TOKEN が設定されていません（環境変数を確かめてください）")
        sys.exit(1)
    return url, token


def call(req):
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.URLError as e:
        print("Apps Script につながりませんでした：", e)
        print("（クラウドの環境の「許可するドメイン」に script.google.com と script.googleusercontent.com があるか確かめてください）")
        sys.exit(1)
    except json.JSONDecodeError:
        print("Apps Script の返事が読めませんでした（URL が正しいか、公開のしかたを確かめてください）")
        sys.exit(1)
    if not data.get("ok"):
        print("Apps Script がことわりました：", data.get("error"))
        sys.exit(1)
    return data


def detect_ext(im, raw):
    """画像の種類から拡張子を決める（紙の写真は .jpg、計算欄の手書きは .png）"""
    name = str(im.get("fileName", "")).lower()
    if raw[:3] == bytes([0xFF, 0xD8, 0xFF]) or im.get("mimeType") == "image/jpeg" or name.endswith((".jpg", ".jpeg")):
        return ".jpg"
    return ".png"


def pull(out):
    url, token = cfg()
    since = (datetime.datetime.utcnow() + datetime.timedelta(hours=9) - datetime.timedelta(days=2)).strftime("%Y-%m-%d")
    q = urllib.parse.urlencode({"mode": "parent", "token": token, "since": since})
    data = call(urllib.request.Request(url + "?" + q))
    os.makedirs(os.path.join(out, "images"), exist_ok=True)
    pend = []
    for im in data.get("pendingImages", []):
        b64 = im.pop("imageBase64", "")
        base = "".join(ch for ch in str(im.get("eventId", "x")) if ch.isalnum() or ch in "_-")
        if b64:
            raw = base64.b64decode(b64)
            name = base + detect_ext(im, raw)
            with open(os.path.join(out, "images", name), "wb") as f:
                f.write(raw)
            im["imageFile"] = os.path.join("images", name)
            im["photo"] = name.endswith(".jpg")
        pend.append(im)
    for key, val in (("events.json", data.get("events", [])), ("pending_images.json", pend),
                     ("requests.json", data.get("requests", [])), ("tag_overrides.json", data.get("tagOverrides", []))):
        with open(os.path.join(out, key), "w", encoding="utf-8") as f:
            json.dump(val, f, ensure_ascii=False, indent=1)
    print(f"記録 {len(data.get('events', []))} 件、まだ見ていない画像 {len(pend)} 枚を {out} に保存しました")


def push(path):
    url, token = cfg()
    with open(path, encoding="utf-8") as f:
        res = json.load(f)
    body = {"token": token, "action": "writeAnalysis"}
    for k in ("aiChecks", "dailyFeedback", "analyzedEventIds", "requestReplies", "tagOverrides"):
        if k in res:
            body[k] = res[k]
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "text/plain;charset=utf-8"}, method="POST")
    data = call(req)
    print("書きもどしました：", json.dumps(data.get("written", {}), ensure_ascii=False))


SECTIONS = ("checks", "tests", "mistakes", "comments", "misses", "vers", "diags", "words", "plog", "ailog", "requests")


def import_state(path):
    """前の版の記録（state の形）を、項目ごとの行にして送る。時刻は古くしておき、アプリでの新しい操作を優先する"""
    url, token = cfg()
    with open(path, encoding="utf-8") as f:
        st = json.load(f)
    at, dev, items = "2026-11-28T00:00:00.000Z", "import", []

    def add(sec, key, val):
        items.append({"section": sec, "itemKey": key, "valueJson": json.dumps(val, ensure_ascii=False), "updatedAt": at, "deviceId": dev})

    for sec in SECTIONS:
        part = st.get(sec) or {}
        if not isinstance(part, dict):
            continue
        for k, v in part.items():
            if sec == "checks":
                for t, done in (v or {}).items():
                    add(sec, k + "|" + t, done)
            elif sec == "plog":
                for u, c in (v or {}).items():
                    add(sec, k + "|" + u + "|" + dev, c)
            else:
                add(sec, k, v)
    for i in range(0, len(items), 300):
        body = {"token": token, "action": "pushState", "items": items[i:i + 300]}
        req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "text/plain;charset=utf-8"}, method="POST")
        call(req)
    print(f"前の版の記録 {len(items)} 件を、同期のシートに入れました")


def main():
    ap = argparse.ArgumentParser(description="勉強の記録のやりとり")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("pull")
    p1.add_argument("--out", required=True)
    p2 = sub.add_parser("push")
    p2.add_argument("--in", dest="inp", required=True)
    p3 = sub.add_parser("import-state")
    p3.add_argument("--in", dest="inp", required=True)
    a = ap.parse_args()
    if a.cmd == "pull":
        pull(a.out)
    elif a.cmd == "import-state":
        import_state(a.inp)
    else:
        push(a.inp)


if __name__ == "__main__":
    main()
