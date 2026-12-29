"""Tibb-e-Masoomeen Instagram agent.

  prepare  make next week's posts (translate, render)
  issue    open the weekly approval issue
  post     publish ONE approved post
  refresh  extend the Instagram token
  check    verify every queued post against the source text
"""
import base64, hashlib, html, json, os, re, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE, SOURCE, POSTS = ROOT / "queue/queue.json", ROOT / "data/source.json", ROOT / "posts"
CFG = json.loads((ROOT / "config.json").read_text("utf-8"))
REPO = os.environ.get("GITHUB_REPOSITORY", "")
LABEL = "approval"

SPEAKERS = {
    "prophet": ("رسول اللہ صلی اللہ علیہ وآلہ وسلم", "The Prophet Muhammad (s)"),
    "ali": ("امیر المومنین علی علیہ السلام", "Imam Ali (a)"),
    "hasan": ("امام حسن علیہ السلام", "Imam Hasan (a)"),
    "husayn": ("امام حسین علیہ السلام", "Imam Husayn (a)"),
    "sajjad": ("امام زین العابدین علیہ السلام", "Imam Zayn al-Abidin (a)"),
    "baqir": ("امام محمد باقر علیہ السلام", "Imam al-Baqir (a)"),
    "sadiq": ("امام جعفر صادق علیہ السلام", "Imam al-Sadiq (a)"),
    "kazim": ("امام موسیٰ کاظم علیہ السلام", "Imam al-Kazim (a)"),
    "rida": ("امام علی رضا علیہ السلام", "Imam al-Rida (a)"),
    "abulhasan": ("امام ابوالحسن علیہ السلام", "Imam Abu al-Hasan (a)"),
    "hadi": ("امام علی نقی علیہ السلام", "Imam al-Hadi (a)"),
    "sadir": ("راوی: سدیر", "Narrated by Sadir"),
    "murazim": ("راوی: مرازم", "Narrated by Murazim"),
}
DISCLAIMER_UR = "یہ حدیث معلومات کے لیے ہے، ڈاکٹر کے مشورے یا علاج کا بدل نہیں۔"
DISCLAIMER_EN = "Shared for learning. Not a substitute for medical advice."


def load(p): return json.loads(p.read_text("utf-8"))
def save(q): QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=1) + "\n", "utf-8")
def sources(): return {r["key"]: r for r in load(SOURCE)}
def log(*a): print(*a, flush=True)


def http(method, url, headers=None, form=None, body=None, timeout=60):
    headers = dict(headers or {})
    data = None
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def why(e):
    """Error text that can never contain a token (tokens go in headers, not URLs)."""
    return f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}"


# ---------- checks ----------
def verify(item, src):
    """The Arabic must be a word-for-word piece of the stored book text."""
    r = src.get(item["key"])
    if not r:
        return "source missing"
    if len(item["excerpt"]) < 12 or item["excerpt"] not in r["arabic"]:
        return "Arabic does not match the book text"
    if item["speaker"] not in SPEAKERS:
        return "unknown speaker"
    if not item["urdu"].strip() or not item["english"].strip():
        return "translation missing"
    return None


def fingerprint(item):
    keys = ("key", "speaker", "excerpt", "topic_ur", "topic_en", "urdu", "english", "note_ur", "note_en")
    return hashlib.sha256("\x1f".join(item[k] for k in keys).encode() + DESIGN.encode()).hexdigest()[:16]


# ---------- text ----------
def show_arabic(t):
    t = re.sub(r"\(\s*صلوات[^)]*\)", "(ع)", t)  # said of the Imams
    t = re.sub(r"[\u064b-\u065f]*\(\s*ص[^)]*\)", " (ص)", t)
    t = re.sub(r"\(\s*ع[^)]*\)", "(ع)", t)
    t = re.sub(r"\s*\[[^\]]*\]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def reference(r):
    return (f"{r['book_ur']}، جلد {r['volume']}، باب کی حدیث نمبر {r['number']}",
            f"{r['book_en']}, vol. {r['volume']}, chapter “{r['chapter']}”, no. {r['number']}")


def caption(item, r):
    su, se = SPEAKERS[item["speaker"]]
    ru, re_ = reference(r)
    out = [f"{item['topic_ur']} | {item['topic_en']}", "", su, show_arabic(item["excerpt"]), "", item["urdu"], "",
           f"{se}:", item["english"], "", f"حوالہ: {ru}", f"Reference: {re_}", r["url"]]
    if r["grade"]:
        out.append(f"درجہ (علامہ مجلسی، مرآۃ العقول): {r['grade']}")
    out += ["", " ".join(x for x in (item["note_ur"], DISCLAIMER_UR) if x),
            " ".join(x for x in (item["note_en"], DISCLAIMER_EN) if x), "", CFG["hashtags"]]
    return "\n".join(out)[:2200]


# ---------- picture ----------
DESIGN = "green-gold-2"  # change this to redraw every waiting picture
GOLD = "#e3c77f"


def page(item, r):
    e = html.escape
    gold = GOLD
    def font(fam, file, w):
        b = base64.b64encode((ROOT / "fonts" / file).read_bytes()).decode()
        return f"@font-face{{font-family:{fam};font-weight:{w};src:url(data:font/woff2;base64,{b})}}"
    fonts = "".join(font(*x) for x in (
        ("Ar", "amiri-arabic-400-normal.woff2", 400), ("Ar", "amiri-arabic-700-normal.woff2", 700),
        ("Ur", "noto-nastaliq-urdu-arabic-400-normal.woff2", 400), ("Ur", "noto-nastaliq-urdu-arabic-700-normal.woff2", 700),
        ("En", "lora-latin-400-normal.woff2", 400), ("En", "lora-latin-700-normal.woff2", 700)))
    tile = ("<svg xmlns='http://www.w3.org/2000/svg' width='96' height='96'><g fill='none' stroke='%s' stroke-opacity='.09' stroke-width='1.5'>"
            "<circle cx='48' cy='48' r='48'/><circle cx='0' cy='0' r='48'/><circle cx='96' cy='0' r='48'/>"
            "<circle cx='0' cy='96' r='48'/><circle cx='96' cy='96' r='48'/></g></svg>" % gold)
    tile = base64.b64encode(tile.encode()).decode()
    su, se = SPEAKERS[item["speaker"]]
    ru, re_ = reference(r)
    handle = f"<div class='en handle'>{e(CFG['page_handle'])}</div>" if CFG["page_handle"] else ""
    note = " ".join(x for x in (item["note_ur"], DISCLAIMER_UR) if x)
    return f"""<!doctype html><meta charset=utf-8><style>{fonts}
*{{box-sizing:border-box;margin:0}}
body{{width:1080px;height:1350px;position:relative;background:url(data:image/svg+xml;base64,{tile}),radial-gradient(circle at 50% 42%,#24604a 0,#1b4334 48%,#14271f 100%);color:#f7f1e1;display:flex;flex-direction:column;padding:62px 84px 54px;text-align:center;overflow:hidden}}
body:before,body:after{{content:"";position:absolute;border:2px solid {gold};border-radius:26px;pointer-events:none}}
body:before{{inset:26px;opacity:.75}} body:after{{inset:36px;border-width:1px;border-radius:18px;opacity:.4}}
.pill{{background:{gold};color:#17352a;font-family:En;font-weight:700;font-size:24px;letter-spacing:.08em;text-transform:uppercase;border-radius:99px;padding:11px 26px 13px}}
.handle{{font-size:24px;color:{gold};line-height:1.5}}
.top{{display:flex;justify-content:space-between;align-items:center;color:{gold}}}
.ur{{font-family:Ur;direction:rtl}} .en{{font-family:En,Ur}} .ar{{font-family:Ar;direction:rtl}}
.top .ur{{font-size:38px;line-height:2}}
#fit{{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;font-size:var(--s);padding:6px 0 26px}}
.who{{color:#f7f1e1;font-size:.62em;line-height:2.1;margin-bottom:.35em}}
#a{{color:{gold};font-size:1.28em;line-height:1.75;font-weight:700;text-wrap:balance}}
hr{{border:0;height:3px;width:120px;background:{gold};margin:.55em auto}}
#u{{font-size:.84em;line-height:2.15;text-wrap:balance}}
#e{{font-size:.68em;line-height:1.45;margin-top:.7em;text-wrap:balance;color:#e9e2d0}}
.ref{{border-top:2px solid {gold};padding-top:14px}}
.ref .ur{{font-size:27px;line-height:2.1;color:{gold}}} .ref .en{{font-size:23px;line-height:1.35}}
.note{{font-size:20px;line-height:2.2;color:#d8d0bd}}
</style><div class=top><span class=ur>طبِّ معصومینؑ</span><span class=pill>{e(item['topic_en'])}</span></div>
<div id=fit><div class="who ur">{e(su)}</div><div id=a class=ar>{e(show_arabic(item['excerpt']))}</div><hr>
<div id=u class=ur>{e(item['urdu'])}</div><div id=e class=en>{e(item['english'])}</div></div>
<div class=ref><div class=ur>{e(ru)}</div><div class=en>{e(se)} · {e(re_)}</div><div class="note ur">{e(note)}</div>{handle}</div>
<script>window.ready=document.fonts.ready.then(async()=>{{await Promise.all([...document.fonts].map(f=>f.load()));
const f=document.getElementById('fit');let s=62;for(;s>24;s--){{f.style.setProperty('--s',s+'px');if(f.scrollHeight<=f.clientHeight&&f.scrollWidth<=f.clientWidth)break}}return s}})</script>"""


def render(items, src):
    todo = [i for i in items if i["status"] == "review" and i.get("rendered") != fingerprint(i)]
    if not todo:
        return
    from playwright.sync_api import sync_playwright
    POSTS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for i in todo:
            pg.set_content(page(i, src[i["key"]]))
            size = pg.evaluate("window.ready")
            if size <= 24:
                log("too long for a picture, dropped:", i["id"])
                i["status"] = "rejected"
                continue
            pg.screenshot(path=str(POSTS / f"{i['id']}.jpg"), type="jpeg", quality=92)
            i["rendered"] = fingerprint(i)
        b.close()
    log("rendered", len(todo))


# ---------- translation of later weeks ----------
PROMPT = """You prepare posts for a Shia hadith page about food, health and hygiene. Below is ONE narration, exactly as printed in the book.

<narration book="{book}" chapter="{chapter}">
{arabic}
</narration>

Use only this text. Never add, complete or correct a hadith from memory.
Set use=false if it is not about food, drink, health, cleanliness or grooming; if it is mainly a legal ruling, an insult or about sexual matters; if following it could harm someone (for example refusing treatment, or a cure claimed for a serious disease); or if you are unsure of its meaning.
excerpt: copy the saying itself WITHOUT the chain of narrators, character for character including every diacritic, as one unbroken piece of the text.
speaker: who speaks the excerpt. Use abulhasan for an unspecified Abu al-Hasan. If the speaker is a companion or unclear, set use=false.
urdu, english: faithful, plain translations of the excerpt only, with no commentary. In Urdu write the salutations as ؐ and ؑ.
topic_ur, topic_en: one to three words.
note_ur, note_en: a short safety caution only where a food or practice carries a known risk, otherwise empty strings."""
FIELDS = ("excerpt", "speaker", "topic_ur", "topic_en", "urdu", "english", "note_ur", "note_en")


def translate(r):
    props = {f: {"type": "string"} for f in FIELDS}
    props["speaker"] = {"type": "string", "enum": [s for s in SPEAKERS if s not in ("sadir", "murazim")] + ["other"]}
    props["use"] = {"type": "boolean"}
    out = http("POST", "https://api.anthropic.com/v1/messages",
               {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
               body={"model": CFG["claude_model"], "max_tokens": 4000,
                     "tools": [{"name": "save_post", "description": "Save the prepared post.",
                                "input_schema": {"type": "object", "properties": props, "required": ["use", *FIELDS]}}],
                     "messages": [{"role": "user", "content": PROMPT.format(book=r["book_en"], chapter=r["chapter"], arabic=r["arabic"])
                                   + "\n\nReply only by calling save_post."}]}, timeout=180)
    return next((c["input"] for c in out["content"] if c["type"] == "tool_use"), None)


def prepare():
    q, src = load(QUEUE), sources()
    settle(q)
    waiting = [i for i in q if i["status"] == "review"]
    need = CFG["posts_per_week"] - len(waiting)
    used = {i["key"] for i in q}
    pool = [r for r in src.values() if r["key"] not in used]
    # a fixed shuffle, so that one chapter does not fill a whole week
    pool.sort(key=lambda r: hashlib.md5(r["key"].encode()).hexdigest())
    if need > 0 and pool and not os.environ.get("ANTHROPIC_API_KEY"):
        log(f"{need} new posts wanted, but ANTHROPIC_API_KEY is not set, so none were translated.")
        pool = []
    n = max((int(i["id"]) for i in q), default=0)
    for r in pool:
        if need <= 0:
            break
        try:
            t = translate(r)
        except urllib.error.HTTPError as e:
            log("Claude API:", why(e))
            break
        n += 1
        item = {"id": f"{n:04d}", "key": r["key"], **{f: str((t or {}).get(f, "")).strip() for f in FIELDS}, "status": "review", "issue": None}
        bad = "not suitable" if not (t and t.get("use")) else verify(item, src)
        if bad:
            item["status"] = "rejected"
            log("skipped", r["key"], bad)
        else:
            need -= 1
        q.append(item)
        save(q)
    for i in q:
        bad = i["status"] == "review" and verify(i, src)
        if bad:
            raise SystemExit(f"post {i['id']}: {bad}")
    render(q, src)
    save(q)


def check():
    q, src = load(QUEUE), sources()
    bad = [(i["id"], verify(i, src)) for i in q if i["status"] != "rejected" and verify(i, src)]
    assert len({i["id"] for i in q}) == len(q), "duplicate ids"
    log(f"{len(q)} posts, {len(src)} narrations in the library, problems: {bad or 'none'}")
    sys.exit(bool(bad))


# ---------- GitHub approval ----------
def gh(method, path, body=None):
    return http(method, f"https://api.github.com/repos/{REPO}{path}",
                {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}, body=body)


def approval_issues():
    out = {}
    for page_no in range(1, 11):
        got = gh("GET", f"/issues?state=all&labels={LABEL}&per_page=100&page={page_no}")
        # only issues this bot opened count: the repo is public
        out.update({i["number"]: i for i in got if i["user"]["login"] == "github-actions[bot]" and "pull_request" not in i})
        if len(got) < 100:
            break
    return out


def ticked(issue):
    return set(re.findall(r"^- \[[xX]\] \*\*(\d{4})\*\*", issue["body"] or "", re.M))


def settle(q):
    """Posts left unticked in a closed issue are dropped."""
    if not (REPO and os.environ.get("GITHUB_TOKEN")):
        return {}
    issues = approval_issues()
    for i in q:
        iss = issues.get(i["issue"])
        if i["status"] == "review" and iss and iss["state"] == "closed" and i["id"] not in ticked(iss):
            i["status"] = "rejected"
    return issues


def issue():
    q, src = load(QUEUE), sources()
    new = [i for i in q if i["status"] == "review" and not i["issue"]]
    if not new:
        return log("nothing new to approve")
    body = ["جو پوسٹ ٹھیک لگے اس کے خانے پر نشان لگائیں۔ صرف نشان والی پوسٹ ہوں گی، ہر پانچ گھنٹے بعد ایک۔",
            "جب سب دیکھ لیں تو یہ issue بند (Close) کر دیں۔ جن پر نشان نہیں ہوگا وہ چھوڑ دی جائیں گی۔", ""]
    for i in new:
        r = src[i["key"]]
        body += [f"- [ ] **{i['id']}** {i['topic_ur']} · [{reference(r)[0]}]({r['url']})", "",
                 f"  <img src=\"{image_url(i)}\" width=\"420\">", ""]
    try:
        gh("POST", "/labels", {"name": LABEL, "color": "2f6f4f"})
    except urllib.error.HTTPError as e:
        if e.code != 422:
            raise
    made = gh("POST", "/issues", {"title": f"ہفتہ وار منظوری: {len(new)} پوسٹس ({datetime.now(timezone.utc):%Y-%m-%d})",
                                  "body": "\n".join(body), "labels": [LABEL], "assignees": [REPO.split("/")[0]]})
    for i in new:
        i["issue"] = made["number"]
    save(q)
    log("opened", made["html_url"])


def image_url(i):
    return f"https://raw.githubusercontent.com/{REPO}/main/posts/{i['id']}.jpg?v={i['rendered']}"


# ---------- Instagram ----------
def ig(method, path, **kw):
    # Tokens from Instagram Login start with "IG". Unified Login, the only choice for new apps, uses the Facebook host.
    host = "graph.instagram.com" if os.environ["IG_TOKEN"].startswith("IG") else "graph.facebook.com"
    return http(method, f"https://{host}/{CFG['graph_version']}/{path}",
                {"Authorization": f"Bearer {os.environ['IG_TOKEN']}"}, **kw)


def account():
    """(id, username) of the page to post to. Never posts to an account other than page_handle."""
    want = CFG["page_handle"].lstrip("@").lower()
    if os.environ["IG_TOKEN"].startswith("IG"):
        me = ig("GET", "me?fields=user_id,username")
        found = [(me["user_id"], me["username"])]
    else:
        ids = [x["id"] for x in ig("GET", "me/assigned_instagram_accounts").get("data", [])]
        found = [(n, ig("GET", f"{n}?fields=username")["username"]) for n in ids]
    for n, name in found:
        if name.lower() == want:
            return n, name
    raise SystemExit(f"the token does not cover @{want}; it covers: {[n for _, n in found] or 'no account'}")


def push(message):
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=True)
    run("add", "queue", "posts")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
        run("commit", "-m", message)
        run("pull", "--rebase")
        run("push")


def post():
    q, src = load(QUEUE), sources()
    issues = settle(q)
    ready = [i for i in q if i["status"] == "review" and i["issue"] in issues and i["id"] in ticked(issues[i["issue"]])]
    if not ready:
        save(q)
        push("Queue update")
        return log("no approved post is waiting")
    i = ready[0]
    bad = verify(i, src) or (i.get("rendered") != fingerprint(i) and "text was edited after the picture was made; run the weekly job")
    if bad:
        raise SystemExit(f"post {i['id']}: {bad}")
    if not os.environ.get("IG_TOKEN"):
        raise SystemExit("IG_TOKEN is not set")
    try:
        user, name = account()
        box = ig("POST", f"{user}/media", form={"image_url": image_url(i), "caption": caption(i, src[i["key"]]),
                                                         "alt_text": f"{i['topic_en']}: {i['english']}"[:900]})["id"]
        for _ in range(30):
            state = ig("GET", f"{box}?fields=status_code")["status_code"]
            if state != "IN_PROGRESS":
                break
            time.sleep(5)
        if state != "FINISHED":
            raise SystemExit(f"Instagram did not accept the picture: {state}")
    except urllib.error.HTTPError as e:
        raise SystemExit("Instagram: " + why(e))
    # Written down BEFORE publishing: if the run dies midway the post is never sent twice.
    i.update(status="publishing", started=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    save(q)
    push(f"Publishing {i['id']}")
    try:
        media = ig("POST", f"{user}/media_publish", form={"creation_id": box})["id"]
    except urllib.error.HTTPError as e:
        if e.code < 500:  # clearly refused, so it is safe to try again next time
            i["status"] = "review"
            save(q)
            push(f"Not published {i['id']}")
        raise SystemExit("Instagram: " + why(e))
    i.update(status="posted", media_id=media)
    save(q)
    push(f"Posted {i['id']}")
    log("posted", i["id"], "to", name)


def refresh():
    if not os.environ.get("IG_TOKEN", "").startswith("IG"):
        return log("nothing to do: only Instagram Login tokens are extended here")
    url = "https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode(
        {"grant_type": "ig_refresh_token", "access_token": os.environ["IG_TOKEN"]})
    try:
        out = http("GET", url)
    except urllib.error.HTTPError as e:
        raise SystemExit("Instagram: " + why(e))
    log("::add-mask::" + out["access_token"])
    subprocess.run(["gh", "secret", "set", "IG_TOKEN", "--repo", REPO], input=out["access_token"], text=True, check=True)
    log("token extended, days left:", out["expires_in"] // 86400)


if __name__ == "__main__":
    cmds = {"prepare": prepare, "issue": issue, "post": post, "refresh": refresh, "check": check}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        raise SystemExit(__doc__)
    cmds[sys.argv[1]]()
