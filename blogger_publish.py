#!/usr/bin/env python3
# 핫트렌드랩 Blogger 자동 발행 스크립트
# 파이썬 표준 라이브러리만 씁니다. 따로 설치할 게 없습니다.
# 사용법은 blogger_publish_guide.md를 보세요.
#
# 하는 일:
# 1. 같은 폴더의 client_secret_*.json을 읽습니다.
# 2. token.json이 없으면 브라우저를 열어 1회 허용을 받습니다.
#    (허용은 본인이 직접 브라우저에서 누릅니다. 아이디/비밀번호를
#     이 스크립트나 채팅에 입력하지 않습니다.)
# 3. Blogger API로 첫 글을 발행합니다.
# 4. token.json은 이 폴더에만 저장됩니다. 외부로 보내지 않습니다.

import glob
import http.server
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCOPE = "https://www.googleapis.com/auth/blogger"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
BLOGGER_API = "https://www.googleapis.com/blogger/v3"
BLOG_URL = "https://hot-trendlab.blogspot.com"
REDIRECT_URI = "http://localhost:8080/"
TOKEN_FILE = os.path.join(SCRIPT_DIR, "token.json")

# GitHub 자동화 설정: GitHub 아이디를 여기에 입력하면,
# 스크립트가 매일 GitHub에서 새 글 목록(drafts.json)을 가져옵니다.
# 예: GITHUB_USER = "jay123"
GITHUB_USER = "choihot2-crypto"
GITHUB_REPO = "hottrendlab-drafts"
PUBLISHED_FILE = os.path.join(SCRIPT_DIR, "published.json")

TITLE = "구글, 2027년 2월 1일부터 AI 에이전트의 지메일·드라이브 접근 방식 바꾼다 — 일반 사용자는 거의 달라지지 않는다"

# 대표 이미지: 이미지 주소(URL)를 여기에 넣으면 글 맨 위에 사진이 들어갑니다.
# 비워두면 사진 없이 글만 발행됩니다.
# 첫 글은 Unsplash 무료 이미지(AI 주제)를 씁니다. 출처는 글 안에 자동 표기됩니다.
FEATURED_IMAGE_URL = "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=1200"
IMAGE_CREDIT = "이미지: Unsplash (무료 사용)"

# 출처 링크: (보이는 이름, 주소) 순서로 적으면 글 끝에 링크 목록이 붙습니다.
SOURCE_LINKS = [
    ("Google Workspace developer release notes", "https://developers.google.com/workspace/release-notes"),
    ("AI & Tech 뉴스 브리핑 2026-11-27", "https://ckarch.kr/daily-briefing/ai-tech-briefing-2026-11-27/"),
]

# 첫 글 본문 (HTML). 초안 파일 blogger-first-post-draft-2026-11-27.md와 같은 내용입니다.
BODY_HTML = """<p>구글이 AI 에이전트가 지메일, 드라이브, 캘린더 같은 워크스페이스 자료에 접근하는 방식을 바꿉니다. 2027년 2월 1일부터 AI 에이전트는 구글의 공식 연결 통로(MCP 서버)를 통해 워크스페이스 자료에 접근해야 하고, 직접 REST API로 부르면 유료 티어라도 Standard 할당량으로 제한됩니다. 직접 연결이 완전히 막히는 게 아닙니다. 지메일·드라이브를 직접 열고 쓰는 일반 사용자에게 달라지는 것은 거의 없습니다.</p>
<h2>언제부터 바뀌나</h2>
<p>2027년 2월 1일부터 Workspace AI Tools Addendum이 효력을 내고, 직접 REST API를 쓰는 AI 에이전트는 유료 티어라도 Standard 할당량으로 제한됩니다. 11월 24일에는 워크스페이스 MCP 서버 8개가 정식 출시됐습니다.</p>
<h2>돈은 얼마나 드나</h2>
<p>기본 등급(표준)은 제품별로 프로젝트당 하루 5,000건까지 무료입니다. 확장 등급은 2027년 4월 1일부터 첫 요청부터 요금이 붙습니다. 요청 1,000건당 0.10~0.50달러, 이메일 읽기와 발송은 0.20달러, 파일 다운로드와 이메일 대화 검색은 0.50달러입니다. 무료 한도는 사람 기준이 아니라 프로젝트 기준이라, 이용자가 많은 AI 회사는 금방 소진될 수 있습니다.</p>
<h2>일반 사용자에게 당장 달라지는 것</h2>
<p>지메일을 직접 열고 쓰는 사람에게는 당장 달라지는 게 거의 없습니다. 달라지는 쪽은 지메일·드라이브를 대신 읽고 정리해 주는 AI 앱이나 에이전트를 만드는 개발자·관리자입니다.</p>
<h2>아직 안 되는 것도 있다</h2>
<p>공개된 지메일 연결로는 검색, 읽기, 초안 만들기는 되지만 발송, 답장, 전달, 초안 수정은 파트너 전용입니다. 드라이브 연결은 이동, 이름 변경, 공유를 지원하지 않습니다. 또 워크스페이스 자료로 만든 AI 기억(임베딩·메모리)은 최대 30일까지만 보관될 수 있고, 학습이나 증류에 쓰는 것도 금지됩니다. 직접 연결(REST API)로 자료를 부르는 에이전트는 유료 등급이어도 약관 위반이 됩니다.</p>
<h2>바뀌지 않는 것</h2>
<p>AI를 쓰지 않는 백업, CRM 동기화 같은 스크립트는 별도 인증(OAuth 클라이언트)을 쓰면 기존대로 운영할 수 있습니다.</p>
<h2>정리</h2>
<p>지메일·드라이브를 대신 정리해 주는 AI를 쓰고 있다면, 2027년 2월 전에 그 앱이 구글 공식 통로로 바꿨는지 확인해 보는 게 좋습니다. 요금이 붙는 확장 기능 위주로 쓴다면 4월 과금 시작 전에 사용량을 한 번 점검해 둘 만합니다.</p>
<p><small>출처: Google Workspace developer release notes (2026-11-24 항목), AI &amp; Tech 뉴스 브리핑 2026-11-27. 이 글은 뉴스 정리이며, 구글 약관 세부 사항은 바뀔 수 있습니다.</small></p>
"""


def load_draft():
    """draft.json이 있으면 그 글을 발행하고, 없으면 아래 첫 글을 발행합니다.
    새 글은 draft.json 파일만 교체하면 됩니다. 스크립트를 고칠 필요 없습니다.
    draft.json 형식:
    {
      "title": "글 제목",
      "content": "<p>글 본문 HTML</p>",
      "image_url": "https://... (없으면 빈 문자열)",
      "image_credit": "이미지: Unsplash (무료 사용)",
      "links": [["보이는 이름", "https://..."], ...],
      "labels": ["AI", "이슈"]
    }
    """
    draft_file = os.path.join(SCRIPT_DIR, "draft.json")
    if not os.path.exists(draft_file):
        return TITLE, BODY_HTML, FEATURED_IMAGE_URL, IMAGE_CREDIT, SOURCE_LINKS, ["AI", "이슈"]
    with open(draft_file, encoding="utf-8") as f:
        d = json.load(f)
    return (
        d.get("title", TITLE),
        d.get("content", BODY_HTML),
        d.get("image_url", ""),
        d.get("image_credit", ""),
        [tuple(x) for x in d.get("links", [])],
        d.get("labels", []),
    )


def load_drafts():
    """새 글 목록을 가져옵니다. 순서:
    1. GITHUB_USER가 입력됐으면 GitHub raw URL에서 drafts.json(배열)을 가져옵니다.
    2. 안 되면 같은 폴더의 drafts.json(배열)을 읽습니다.
    3. 안 되면 같은 폴더의 draft.json(1개 글)을 읽습니다.
    4. 다 없으면 스크립트 안의 첫 글을 1개 발행합니다.
    각 글 형식: {"title":..., "content":..., "image_url":..., "image_credit":...,
                 "links": [[이름, 주소], ...], "labels": ["AI", "이슈"]}
    """
    # GitHub Actions(클라우드) 모드: LOCAL_DRAFTS_ONLY=1이면
    # GitHub raw URL을 거치지 않고 같은 폴더의 drafts.json을 바로 읽습니다.
    if GITHUB_USER and not os.environ.get("LOCAL_DRAFTS_ONLY"):
        url = (
            "https://raw.githubusercontent.com/" + GITHUB_USER + "/"
            + GITHUB_REPO + "/main/drafts.json"
        )
        try:
            req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.load(resp)
            if isinstance(data, list):
                print("GitHub에서 새 글", len(data), "개를 가져왔습니다.")
                return data
        except Exception as e:
            print("GitHub에서 가져오기 실패, 로컬 파일을 봅니다:", e)

    drafts_file = os.path.join(SCRIPT_DIR, "drafts.json")
    if os.path.exists(drafts_file):
        with open(drafts_file, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else [data]

    title, body, image_url, image_credit, links, labels = load_draft()
    return [{
        "title": title, "content": body, "image_url": image_url,
        "image_credit": image_credit, "links": links, "labels": labels,
    }]


def load_published():
    if os.path.exists(PUBLISHED_FILE):
        with open(PUBLISHED_FILE, encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_published(titles):
    with open(PUBLISHED_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(titles), f, ensure_ascii=False, indent=2)


def find_client_secret():
    # GitHub Actions(클라우드) 모드: 환경변수에서 먼저 읽습니다.
    env_id = os.environ.get("BLOGGER_CLIENT_ID")
    env_secret = os.environ.get("BLOGGER_CLIENT_SECRET")
    if env_id and env_secret:
        return env_id, env_secret
    files = sorted(glob.glob(os.path.join(SCRIPT_DIR, "client_secret*.json")))
    if not files:
        print("client_secret_*.json 파일을 이 스크립트와 같은 폴더에 넣어주세요.")
        print("구글 클라우드에서 다운받은 JSON 파일입니다. 파일 이름은 바꾸지 마세요.")
        sys.exit(1)
    with open(files[0], encoding="utf-8") as f:
        data = json.load(f)
    # 데스크톱 앱 JSON은 "installed" 키 아래에 있습니다.
    client = data.get("installed") or data.get("web") or {}
    return client.get("client_id"), client.get("client_secret")


def http_post(url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def http_json(url, token, method="GET", payload=None):
    import urllib.error
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "Bearer " + token)
    if payload is not None:
        req.add_header("Content-Type", "application/json")
    # 구글 API가 429(너무 많은 요청)를 내면 잠깐 기다렸다가 다시 시도합니다.
    # 8개를 한 번에 올릴 때 터지는 속도 제한을 피하기 위함입니다.
    for attempt, wait in enumerate([15, 30, 60]):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            print("구글에서 온 에러 내용:", e.read().decode("utf-8", "ignore"))
            if e.code == 429 and attempt < 2:
                print(f"속도 제한(429)이 걸렸습니다. {wait}초 기다렸다가 다시 시도합니다.")
                time.sleep(wait)
                continue
            raise


def get_auth_code(client_id):
    """브라우저를 열어 사용자가 직접 허용하게 하고, 코드를 받아옵니다."""
    code_holder = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            if "code" in params:
                code_holder["code"] = params["code"][0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    "<h1>허용 완료</h1><p>이 창은 닫아도 됩니다. 스크립트로 돌아가세요.</p>".encode("utf-8")
                )
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"code not found")

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("localhost", 8080), Handler)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()

    params = {
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
    }
    url = AUTH_URL + "?" + urllib.parse.urlencode(params)
    print("브라우저가 열립니다. 구글 계정으로 로그인하고 '허용'을 눌러주세요.")
    print("열리지 않으면 이 주소를 직접 브라우저에 붙여넣으세요:")
    print(url)
    webbrowser.open(url)
    thread.join(timeout=300)
    server.server_close()
    if "code" not in code_holder:
        print("허용 코드를 받지 못했습니다. 다시 실행해 주세요.")
        sys.exit(1)
    return code_holder["code"]


def load_token(client_id, client_secret):
    # GitHub Actions(클라우드) 모드: 환경변수의 refresh_token으로 바로 갱신합니다.
    env_refresh = os.environ.get("BLOGGER_REFRESH_TOKEN")
    if env_refresh:
        new = http_post(TOKEN_URL, {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": env_refresh,
            "grant_type": "refresh_token",
        })
        return new["access_token"]

    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, encoding="utf-8") as f:
            token = json.load(f)
        # refresh_token으로 새 access_token을 받습니다.
        if token.get("refresh_token"):
            try:
                new = http_post(TOKEN_URL, {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "refresh_token": token["refresh_token"],
                    "grant_type": "refresh_token",
                })
                token["access_token"] = new["access_token"]
                with open(TOKEN_FILE, "w", encoding="utf-8") as f:
                    json.dump(token, f)
                return token["access_token"]
            except Exception as e:
                print("토큰 갱신 실패, 다시 허용을 받습니다:", e)

    code = get_auth_code(client_id)
    token = http_post(TOKEN_URL, {
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code",
    })
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump(token, f)
    print("token.json을 저장했습니다. 다음부터는 허용을 다시 안 눌러도 됩니다.")
    return token["access_token"]


def main():
    draft = "--draft" in sys.argv
    client_id, client_secret = find_client_secret()
    if not client_id or not client_secret:
        print("client_secret JSON에서 client_id / client_secret을 찾지 못했습니다.")
        sys.exit(1)

    access_token = load_token(client_id, client_secret)

    # 블로그 ID 조회: 주소로 찾는 방식(byUrl)이 400을 내서,
    # 내 계정의 블로그 목록에서 hot-trendlab을 고르는 방식으로 바꿨습니다.
    blogs = http_json(BLOGGER_API + "/users/self/blogs", access_token)
    blog = None
    for b in blogs.get("items", []):
        if "hot-trendlab" in b.get("url", ""):
            blog = b
            break
    if blog is None and blogs.get("items"):
        blog = blogs["items"][0]
    if blog is None:
        print("내 계정에서 블로그를 찾지 못했습니다. 블로그 만든 계정으로 허용했는지 확인해 주세요.")
        print("받은 목록:", blogs)
        sys.exit(1)
    blog_id = blog["id"]
    print("블로그 확인:", blog.get("name"), blog_id)

    # 발행 (기본은 바로 발행, --draft를 붙이면 초안으로 저장)
    # GitHub/local drafts.json에 있는 새 글을 전부 발행합니다.
    # 이미 발행한 제목은 published.json에 기록돼 다시 안 올라갑니다.
    drafts = load_drafts()
    published = load_published()
    new_drafts = [d for d in drafts if d.get("title") not in published]
    if not new_drafts:
        print("새 글이 없습니다. 이미 발행한 글입니다.")
        return
    for d in new_drafts:
        title = d.get("title", TITLE)
        body_html = d.get("content", BODY_HTML)
        image_url = d.get("image_url", "")
        image_credit = d.get("image_credit", "")
        links = [tuple(x) for x in d.get("links", [])]
        labels = d.get("labels", [])
        content = body_html
        if image_url:
            content = (
                '<p><img src="' + image_url + '" alt="대표 이미지" '
                'style="max-width:100%;height:auto;"></p>'
                + ('<p><small>' + image_credit + "</small></p>" if image_credit else "")
                + content
            )
        if links:
            links_html = "<h2>출처</h2><ul>"
            for name, url in links:
                links_html += '<li><a href="' + url + '">' + name + "</a></li>"
            links_html += "</ul>"
            content = content + links_html
        # 같은 제목의 글이 이미 있으면 새로 발행하지 않고 내용을 업데이트합니다.
        # (기사 사진 추가 같은 수정용)
        existing = http_json(
            BLOGGER_API + "/blogs/" + blog_id + "/posts/search?q="
            + urllib.parse.quote(title), access_token)
        items = existing.get("items", [])
        match = next((p for p in items if p.get("title") == title), None)
        if match:
            post = http_json(
                BLOGGER_API + "/blogs/" + blog_id + "/posts/" + match["id"],
                access_token, method="PUT", payload={
                    "title": title,
                    "content": content,
                    "labels": labels,
                })
            print("기존 글을 업데이트했습니다.")
            print("제목:", post.get("title"))
            print("주소:", post.get("url"))
            published.add(title)
            save_published(published)
            time.sleep(2)  # 글을 연달아 올릴 때 속도 제한에 걸리지 않게 잠깐 쉽니다.
            continue
        post_url = BLOGGER_API + "/blogs/" + blog_id + "/posts/"
        if draft:
            post_url += "?isDraft=true"
        post = http_json(post_url, access_token, method="POST", payload={
            "title": title,
            "content": content,
            "labels": labels,
        })
        print("완료!")
        print("제목:", post.get("title"))
        print("주소:", post.get("url"))
        published.add(title)
        save_published(published)
        time.sleep(2)  # 글을 연달아 올릴 때 속도 제한에 걸리지 않게 잠깐 쉽니다.
        if draft:
            print("초안으로 저장했습니다. Blogger에서 확인하고 발행 버튼을 눌러주세요.")


if __name__ == "__main__":
    main()
