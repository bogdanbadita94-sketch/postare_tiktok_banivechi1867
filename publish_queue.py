"""Publish at most ONE due clip from pachete/queue.json to @bani.vechi1867 via TikTok Studio.

Run by GitHub Actions. With auto=false only slot 0 (the test clip) is eligible.
With auto=true, slot k is due at start + k*interval_hours. A clip left in
'submitting'/'needs_attention' blocks everything until reconciled by hand.
"""
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from main import load_session
from storage import Ledger, PipelineError, begin_attempt, mark_submitting, mark_published
from publisher import verify_account, existing_posts, upload_and_configure, submit_and_verify, validate_description

ACCOUNT = "bani.vechi1867"
TZ = ZoneInfo("Europe/Bucharest")


def summary(text):
    import os
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a") as out:
            out.write(text + "\n")
    print(text)


def due_item(queue, clips, now):
    for item in sorted(queue["items"], key=lambda i: i["slot"]):
        if clips.get(item["id"], {}).get("status") == "published":
            continue
        if not queue.get("auto"):
            return item if item["slot"] == 0 else None
        start = datetime.fromisoformat(queue["start"])
        when = start + timedelta(hours=queue["interval_hours"] * item["slot"])
        return item if now >= when else None
    return None


def run():
    from playwright.sync_api import sync_playwright
    queue = json.loads(Path("pachete/queue.json").read_text())
    if queue["account"] != ACCOUNT:
        raise PipelineError("queue_account_invalid")
    ledger = Ledger()
    state = ledger.load()
    if state.get("account") != ACCOUNT:
        raise PipelineError("ledger_account_mismatch")
    if any(c["status"] in ("submitting", "needs_attention") for c in state["clips"].values()):
        summary("Oprit: o publicare anterioară necesită verificare manuală (submitting/needs_attention).")
        return 1
    now = datetime.now(TZ)
    item = due_item(queue, state["clips"], now)
    if item is None:
        summary(f"Niciun clip scadent la {now:%Y-%m-%d %H:%M}.")
        return 0
    video = Path(item["video"])
    if hashlib.sha256(video.read_bytes()).hexdigest() != item["sha256"]:
        raise PipelineError("video_hash_mismatch")
    description = validate_description(item["description"])
    clip = state["clips"].get(item["id"])
    if clip and clip.get("attempts", 0) >= 2 and clip["status"] != "published":
        summary(f"Oprit: {item['id']} a eșuat de 2 ori; necesită verificare.")
        return 1
    if not clip:
        clip = {"coin_id": item["id"], "status": "ready", "attempts": 0, "request_key": "queue:" + item["id"],
                "video_sha256": item["sha256"], "duration": item["duration"],
                "approval": "User requested automatic posting of this package (2026-12-02) and accepted the browser-automation risk.",
                "sound": {"title": "Fără sunet", "artist": "-", "source": "Silent clip"}, "post_url": None}
        state["clips"][item["id"]] = clip
        state["requests"][clip["request_key"]] = item["id"]
        ledger.save()
    session = load_session()
    directory = Path("reports/run"); directory.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            begin_attempt(clip); ledger.save()
            context = browser.new_context(storage_state=session, locale="en-US", timezone_id="Europe/Bucharest")
            page = context.new_page(); page.set_default_timeout(15000)
            try:
                clip["stage"] = "verify_account"; verify_account(page)
                clip["stage"] = "baseline_posts"; baseline = existing_posts(context)
                clip["stage"] = "configure_upload"; ledger.save()
                post, settings = upload_and_configure(page, video, directory, description)
                clip["settings"] = settings; ledger.save()

                def before_submit():
                    mark_submitting(clip); ledger.save()
                url = submit_and_verify(page, context, post, baseline, before_submit, expected_duration=item["duration"])
                mark_published(state, clip, url)
                clip["stage"] = "verified_public_playback"; clip.pop("last_error", None); ledger.save()
                summary(f"Publicat: {item['id']} -> {url}")
                return 0
            except Exception as error:
                clip["last_error"] = str(error) if isinstance(error, PipelineError) else "browser_error"
                clip["error_type"] = type(error).__name__
                clip["diagnostic"] = getattr(error, "diagnostic", {})
                if clip["status"] == "submitting":
                    clip["status"] = "needs_attention"
                ledger.save()
                summary(f"Eșec la {item['id']}: {clip['last_error']} (etapa {clip.get('stage')}, status {clip['status']}).")
                return 1
            finally:
                context.close()
        finally:
            browser.close()


if __name__ == "__main__":
    raise SystemExit(run() or 0)
