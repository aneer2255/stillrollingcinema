#!/usr/bin/env python3
"""Upload a Short from the videos folder to YouTube.

  python3 upload.py                 list the videos and what has been uploaded
  python3 upload.py next            upload the next one that is not on YouTube yet
  python3 upload.py NAME            upload videos/NAME.mp4
  add --private or --unlisted       (the default is public)
  python3 upload.py --sign-out      remove the tool's access and its saved sign-in
  add --at "2027-01-05 18:30"       publish at that time, in this computer's time zone

Each video needs videos/NAME.txt: the title on line 1, "Tags: a, b" on line 2,
then an empty line and the description.

In the cloud, the sign-in comes from YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN
(see .github/workflows/publish.yml). On a computer, a browser opens for it.
"""
import argparse, base64, hashlib, http.server, json, os, secrets, sys, time
import urllib.error, urllib.parse, urllib.request, webbrowser
from datetime import datetime, timezone
from pathlib import Path

HANDLE = "@stillrollingcinema"  # refuse to upload to any other channel
SITE = "https://aneer2255.github.io/stillrollingcinema"
YOUTUBE_TERMS = "https://www.youtube.com/t/terms"
AGREEMENT = f"""This tool uses YouTube API Services. Please read these first:
  Privacy policy of this tool:  {SITE}/privacy.html
  Terms of this tool:           {SITE}/terms.html
  YouTube Terms of Service:     {YOUTUBE_TERMS}
  Google Privacy Policy:        https://policies.google.com/privacy
By using this tool you agree to be bound by the YouTube Terms of Service."""
CERTIFY = f"""By uploading, you certify that this content complies with the YouTube Terms of Service
(including the Community Guidelines) at {YOUTUBE_TERMS}.
Do not violate others' copyright or privacy rights."""
REVOKE = "https://oauth2.googleapis.com/revoke"
AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
HERE = Path(__file__).resolve().parent
VIDEOS, DONE = HERE / "videos", HERE / "uploaded.json"
KEYS = Path.home() / ".config" / "still-rolling-cinema"  # sign-in files stay out of the repository
CHUNK = 8 * 1024 * 1024
RETRY = 1  # seconds, doubled after each failure


def call(url, data=None, headers=None, method=None):
    request = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(request, timeout=120) as r:
        return r.headers, r.read()


def explain(error):
    body = error.read().decode(errors="replace")
    try:
        e = json.loads(body)
        return e["error"]["message"] if isinstance(e["error"], dict) else e.get("error_description", e["error"])
    except (ValueError, KeyError, TypeError):
        return body[:300]


def save_private(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(value, f)


def client():
    if os.environ.get("YT_REFRESH_TOKEN"):
        return {"client_id": os.environ["YT_CLIENT_ID"].strip(), "client_secret": os.environ["YT_CLIENT_SECRET"].strip()}
    path = KEYS / "client_secret.json"
    if not path.exists():
        sys.exit(f"Missing {path}\nSee 'First-time setup' in README.md.")
    return json.loads(path.read_text())["installed"]


def sign_in(c):
    """Open Google's sign-in page and catch the answer on this computer."""
    state, verifier, answer = secrets.token_urlsafe(24), secrets.token_urlsafe(64), {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == state:
                answer.update(q)
            self.send_response(200 if answer else 400)
            self.end_headers()
            self.wfile.write(b"Done. You can close this tab.")

        def log_message(self, *_):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    redirect = f"http://127.0.0.1:{server.server_port}"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    url = AUTH + "?" + urllib.parse.urlencode(dict(
        client_id=c["client_id"], redirect_uri=redirect, response_type="code", scope=SCOPES, state=state,
        code_challenge=challenge, code_challenge_method="S256", access_type="offline", prompt="consent"))
    print("Sign in with the Google account of the channel. If no page opens, visit:\n" + url)
    webbrowser.open(url)
    while not answer:
        server.handle_request()
    server.server_close()
    if "code" not in answer:
        sys.exit("Sign-in was not completed: " + answer.get("error", "unknown reason"))
    return exchange(c, grant_type="authorization_code", code=answer["code"], redirect_uri=redirect, code_verifier=verifier)


def exchange(c, **fields):
    data = urllib.parse.urlencode(dict(client_id=c["client_id"], client_secret=c["client_secret"], **fields)).encode()
    return json.loads(call(TOKEN, data)[1])


def agree():
    """Ask once for agreement to the privacy policy and terms, before any access."""
    if os.environ.get("YT_REFRESH_TOKEN"):  # agreed to when the owner added the secrets (README.md)
        return
    if (KEYS / "agreed.json").exists():
        return
    print(AGREEMENT)
    if input("Type yes to agree: ").strip().lower() != "yes":
        sys.exit("Nothing was uploaded.")
    save_private(KEYS / "agreed.json", {"agreed": datetime.now(timezone.utc).isoformat(timespec="seconds")})


def sign_out():
    """Withdraw access at Google and delete what this tool saved about the sign-in."""
    path = KEYS / "token.json"
    if path.exists():
        try:
            call(REVOKE, urllib.parse.urlencode({"token": json.loads(path.read_text())["refresh_token"]}).encode())
        except urllib.error.HTTPError as e:
            if e.code != 400:  # 400: the access had already ended
                raise
        path.unlink()
    (KEYS / "agreed.json").unlink(missing_ok=True)
    print("Signed out. The saved sign-in is deleted. You can check access at https://myaccount.google.com/permissions")


def access_token():
    c, path = client(), KEYS / "token.json"
    if os.environ.get("YT_REFRESH_TOKEN"):
        return exchange(c, grant_type="refresh_token", refresh_token=os.environ["YT_REFRESH_TOKEN"].strip())["access_token"]
    if path.exists():
        try:
            return exchange(c, grant_type="refresh_token", refresh_token=json.loads(path.read_text())["refresh_token"])["access_token"]
        except urllib.error.HTTPError as e:
            if e.code not in (400, 401):
                raise
            print("The saved sign-in has expired.")
    token = sign_in(c)
    save_private(path, {"refresh_token": token["refresh_token"]})
    return token["access_token"]


def details(name):
    video, text = VIDEOS / f"{name}.mp4", VIDEOS / f"{name}.txt"
    for p in (video, text):
        if not p.exists():
            sys.exit(f"Missing {p}")
    title, tags, _, *rest = text.read_text(encoding="utf-8").split("\n")
    description = "\n".join(rest).strip()
    if not tags.startswith("Tags:"):
        sys.exit(f"Line 2 of {text.name} must start with 'Tags:'")
    if not 0 < len(title) <= 100 or len(description.encode()) > 5000 or set("<>") & set(title + description):
        sys.exit("The title can have 100 characters and the description 5,000 bytes, without < or >.")
    return video, title, [t.strip() for t in tags[5:].split(",") if t.strip()], description


def send(video, body, auth):
    size = video.stat().st_size
    headers, _ = call(API + "/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", json.dumps(body).encode(),
                      {**auth, "Content-Type": "application/json", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
    url, sent, failures = headers["Location"], 0, 0
    with video.open("rb") as f:
        while True:
            f.seek(sent)
            part = f.read(CHUNK) if failures == 0 else b""  # after a failure, first ask how much arrived
            span = f"bytes {sent}-{sent + len(part) - 1}/{size}" if part else f"bytes */{size}"
            try:
                result = json.loads(call(url, part, {**auth, "Content-Range": span}, "PUT")[1])
                print("\rUploaded 100%")
                return result
            except urllib.error.HTTPError as e:
                if e.code == 308:
                    got = e.headers.get("Range")
                    sent, failures = (int(got.rsplit("-", 1)[1]) + 1 if got else 0), 0
                    print(f"\rUploaded {sent * 100 // size}%", end="", flush=True)
                    continue
                if e.code < 500:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                pass
            failures += 1
            if failures > 6:
                sys.exit("\nThe connection kept failing. Check YouTube Studio before you try again.")
            time.sleep(2 ** failures * RETRY)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name", nargs="?")
    p.add_argument("--private", action="store_true")
    p.add_argument("--unlisted", action="store_true")
    p.add_argument("--at")
    p.add_argument("--sign-out", action="store_true")
    a = p.parse_args()
    if a.sign_out:
        return sign_out()
    done = json.loads(DONE.read_text()) if DONE.exists() else {}
    names = sorted(v.stem for v in VIDEOS.glob("*.mp4"))
    if not a.name:
        for n in names:
            print(f"{n}: {done.get(n, 'not uploaded')}")
        return
    if a.name == "next":
        a.name = next((n for n in names if n not in done), None) or sys.exit("Everything is uploaded.")
    if a.name in done:
        print(f"{a.name} is already on YouTube: {done[a.name]}")
        return
    video, title, tags, description = details(a.name)
    wanted = "private" if a.private else "unlisted" if a.unlisted else "public"
    status = {"privacyStatus": wanted, "selfDeclaredMadeForKids": False}
    if a.at:
        when = datetime.strptime(a.at, "%Y-%m-%d %H:%M").astimezone()
        if when <= datetime.now(timezone.utc):
            sys.exit("--at must be in the future.")
        status.update(privacyStatus="private", publishAt=when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    agree()
    auth = {"Authorization": "Bearer " + access_token()}
    items = json.loads(call(API + "/youtube/v3/channels?part=snippet&mine=true", headers=auth)[1]).get("items", [])
    handle = items[0]["snippet"].get("customUrl", "") if items else "no channel"
    if handle.lower() != HANDLE:
        (KEYS / "token.json").unlink(missing_ok=True)
        sys.exit(f"You signed in to {handle}, not {HANDLE}. Nothing was uploaded. Run it again and choose the right account.")
    print(f"Uploading to {handle}\n  Title: {title}\n  Visibility: {'scheduled for ' + a.at if a.at else wanted}\n{CERTIFY}")
    result = send(video, {"snippet": {"title": title, "description": description, "tags": tags, "categoryId": "24"}, "status": status}, auth)
    done[a.name] = "https://www.youtube.com/shorts/" + result["id"]
    DONE.write_text(json.dumps(done, indent=1) + "\n")
    got = json.loads(call(API + "/youtube/v3/videos?part=status&id=" + result["id"], headers=auth)[1])["items"][0]["status"]
    print(done[a.name], "is", got["privacyStatus"] + (f", publishing at {a.at}" if got.get("publishAt") else ""))
    if got["privacyStatus"] != status["privacyStatus"] or (a.at and not got.get("publishAt")):
        print("YouTube did not apply the visibility you asked for. Check the video in YouTube Studio for the reason.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        sys.exit(f"\nYouTube refused the request ({e.code}): {explain(e)}")
    except urllib.error.URLError as e:
        sys.exit(f"\nNo connection: {e.reason}")
    except KeyboardInterrupt:
        sys.exit("\nStopped.")
