"""Read-only TikTok cloud authentication check. No publishing implementation yet."""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


class SessionFormatError(ValueError):
    pass


def tiktok_host(host):
    host = (host or "").lstrip(".").lower()
    return host == "tiktok.com" or host.endswith(".tiktok.com")


def parse_session(raw):
    """Accept Playwright state, cookie export, or a raw hexadecimal sessionid."""
    raw = raw.strip()
    if not raw:
        raise SessionFormatError("secret_missing")
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        # A single sessionid may work, but only the cloud test can confirm it.
        if not re.fullmatch(r"[0-9a-fA-F]{32,128}", raw):
            if re.match(r"^(pbcopy|cat|python3?|open|cd)\s", raw):
                raise SessionFormatError("secret_contains_command") from None
            if raw.startswith(("/", "~/", ".secrets/")):
                raise SessionFormatError("secret_contains_path") from None
            if raw.startswith("```"):
                raise SessionFormatError("secret_contains_code_fence") from None
            if raw.startswith(("{", "[")):
                raise SessionFormatError("secret_json_malformed") from None
            raise SessionFormatError("secret_format_invalid") from None
        data = {"cookies": [{"name": "sessionid", "value": raw,
                            "domain": ".tiktok.com", "path": "/",
                            "secure": True, "httpOnly": True, "sameSite": "Lax"}]}
    if isinstance(data, list):
        data = {"cookies": data}
    if not isinstance(data, dict) or not isinstance(data.get("cookies"), list):
        raise SessionFormatError("secret_json_shape_invalid")
    cookies = []
    for cookie in data["cookies"]:
        if not isinstance(cookie, dict):
            raise SessionFormatError("secret_format_invalid")
        domain = cookie.get("domain", "")
        if not isinstance(domain, str):
            raise SessionFormatError("secret_format_invalid")
        if not tiktok_host(domain):
            continue
        if not all(isinstance(cookie.get(key), str) and cookie[key]
                   for key in ("name", "value")):
            raise SessionFormatError("secret_format_invalid")
        clean = {key: cookie[key] for key in ("name", "value", "domain")}
        clean["path"] = cookie.get("path") or "/"
        if not isinstance(clean["path"], str) or not clean["path"].startswith("/"):
            raise SessionFormatError("secret_format_invalid")
        for key in ("secure", "httpOnly"):
            clean[key] = bool(cookie.get(key, key == "secure"))
        # Browser cookie-export extensions use several different spellings.
        same_site = str(cookie.get("sameSite", "Lax")).lower()
        clean["sameSite"] = {"strict": "Strict", "none": "None",
                             "no_restriction": "None"}.get(same_site, "Lax")
        expiry = cookie.get("expires", cookie.get("expirationDate", -1))
        if not isinstance(expiry, (int, float)) or isinstance(expiry, bool):
            raise SessionFormatError("secret_format_invalid")
        clean["expires"] = expiry
        cookies.append(clean)
    if not cookies:
        raise SessionFormatError("tiktok_cookies_missing")
    origins = data.get("origins", [])
    if not isinstance(origins, list):
        raise SessionFormatError("secret_format_invalid")
    safe_origins = []
    for origin in origins:
        if not isinstance(origin, dict) or not isinstance(origin.get("origin"), str):
            raise SessionFormatError("secret_format_invalid")
        url = urlparse(origin["origin"])
        if url.scheme == "https" and tiktok_host(url.hostname):
            safe_origins.append(origin)
    return {"cookies": cookies, "origins": safe_origins}


def load_session():
    for name in ("TIKTOK_STORAGE_STATE", "TIKTOK_SESSION", "IKTOK_SESSION"):
        value = os.environ.pop(name, "")
        if value.strip():
            return parse_session(value)
    raise SessionFormatError("secret_missing")


MESSAGES = {
    "secret_missing": "Secretul TikTok nu este disponibil workflow-ului.",
    "secret_format_invalid": "Secretul nu contine un storage state JSON, un export JSON de cookie-uri sau un sessionid valid.",
    "secret_contains_command": "Secretul contine o comanda de terminal in locul continutului fisierului de sesiune.",
    "secret_contains_path": "Secretul contine o cale de fisier in locul continutului fisierului de sesiune.",
    "secret_contains_code_fence": "Secretul contine un bloc Markdown; introdu numai continutul JSON al fisierului.",
    "secret_json_malformed": "Secretul pare JSON, dar este incomplet sau are sintaxa incorecta.",
    "secret_json_shape_invalid": "Secretul este JSON, dar nu are lista cookies necesara unui storage state sau export de cookie-uri.",
    "secret_valid_format": "Formatul secretului este valid. Autentificarea trebuie verificata separat in browserul cloud.",
    "tiktok_cookies_missing": "Datele primite nu contin cookie-uri pentru domeniul TikTok.",
    "verification_required": "TikTok cere verificare suplimentara in cloud. Nu a fost ocolita.",
    "login_required": "TikTok cere autentificare; sesiunea nu a fost acceptata in cloud.",
    "studio_unavailable": "Pagina de incarcare TikTok Studio nu a putut fi confirmata in cloud.",
    "account_unverified": "TikTok Studio s-a deschis, dar identitatea contului nu a putut fi confirmata.",
    "account_mismatch": "Contul din sesiune nu este @bani.vechi1867. Testul a fost oprit.",
    "browser_error": "Verificarea browserului a esuat. Datele sesiunii nu au fost afisate.",
    "authenticated": "Accesul la incarcarea TikTok Studio si profilul @bani.vechi1867 au fost confirmate in cloud.",
}


def write_result(status):
    result = {"status": status, "message": MESSAGES[status],
              "expected_account": "bani.vechi1867", "published": False,
              "recurring_publishing_enabled": False}
    diagnostic = getattr(check_session, "diagnostic", None)
    if diagnostic:
        result["diagnostic"] = diagnostic
    observed = getattr(check_session, "observed_account", None)
    if observed:
        result["observed_account"] = observed
    print(json.dumps(result, ensure_ascii=False))
    target = Path("reports/session-check.json")
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as output:
            output.write("## TikTok cloud session check\n\n" + MESSAGES[status] +
                         "\n\nNu s-a incarcat sau publicat niciun clip. Programarea recurenta este inactiva.\n")
    return 0 if status in ("authenticated", "secret_valid_format") else 1


def check_session(state):
    check_session.observed_account = None
    check_session.diagnostic = None
    from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            context = browser.new_context(storage_state=state, locale="en-US",
                                          timezone_id="Europe/Bucharest")
            page = context.new_page()
            page.set_default_timeout(20000)
            page.goto("https://www.tiktok.com/tiktokstudio/upload", wait_until="domcontentloaded",
                      timeout=60000)
            upload = page.get_by_role("button", name=re.compile(r"^Select videos?$"))
            try:
                upload.wait_for(state="visible", timeout=45000)
            except BrowserTimeout:
                body = page.locator("body").inner_text(timeout=5000).lower()
                if any(word in body for word in ("captcha", "verify to continue", "security verification")):
                    return "verification_required"
                if "/login" in page.url or page.get_by_role("button", name=re.compile(r"log in", re.I)).count():
                    return "login_required"
                check_session.diagnostic = {
                    "page_path": urlparse(page.url).path[:120],
                    "visible_buttons": page.get_by_role("button").evaluate_all(
                        "els=>els.filter(e=>e.getClientRects().length).map(e=>(e.innerText||e.getAttribute('aria-label')||'').slice(0,80)).filter(Boolean).slice(0,20)"),
                    "notice_flags": {word: word in body for word in (
                        "something went wrong", "try again", "access denied", "verify", "cookies", "upload", "log in", "account suspended")}
                }
                return "studio_unavailable"
            # Observed TikTok Studio profile menu; no uploads or posting clicks.
            menu = page.locator('button[aria-haspopup="dialog"]')
            if menu.count() != 1:
                check_session.diagnostic = {
                    "profile_menu_count": menu.count(),
                    "button_labels": page.get_by_role("button").evaluate_all("els=>els.filter(e=>e.getClientRects().length).map(e=>({text:(e.innerText||'').slice(0,60),label:e.getAttribute('aria-label'),popup:e.getAttribute('aria-haspopup')})).slice(0,20)"),
                    "profile_links": page.locator('a[href*="/@"]').evaluate_all("els=>els.map(e=>({text:(e.innerText||'').slice(0,60),path:new URL(e.href).pathname})).slice(0,10)")
                }
                return "account_unverified"
            menu.click()
            profile = page.get_by_role("link", name="Profile", exact=True)
            try:
                profile.wait_for(state="visible", timeout=10000)
            except BrowserTimeout:
                return "account_unverified"
            url = urlparse(profile.get_attribute("href") or "")
            if url.netloc and not tiktok_host(url.hostname):
                return "account_unverified"
            public_handle = re.fullmatch(r"/@([A-Za-z0-9_.]{1,24})/?", url.path)
            if public_handle:
                check_session.observed_account = public_handle.group(1)
            if url.path.rstrip("/") != "/@bani.vechi1867":
                return "account_mismatch"
            return "authenticated"
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-session", action="store_true",
                        help="Read-only authentication check; never uploads or publishes")
    mode.add_argument("--validate-session", action="store_true",
                      help="Validate secret format only; no browser or network")
    args = parser.parse_args()
    try:
        state = load_session()
        status = "secret_valid_format" if args.validate_session else check_session(state)
    except SessionFormatError as error:
        status = str(error)
    except Exception:
        # Browser exceptions may include supplied arguments. Never log them.
        status = "browser_error"
    return write_result(status)


if __name__ == "__main__":
    sys.exit(main())
