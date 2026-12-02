"""Durable publication ledger with GitHub Contents API compare-and-swap writes."""
import base64
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


class PipelineError(RuntimeError):
    """Only fixed, non-sensitive error codes may be used as messages."""


REPOSITORY = "bogdanbadita94-sketch/postare_tiktok_banivechi1867"


class Ledger:
    def __init__(self, path="state/publishing.json", local=False):
        self.path = path
        self.local = local
        self.sha = None
        self.token = os.environ.get("GH_TOKEN", "")
        self.state = None

    def api(self, method, payload=None):
        if not self.token:
            raise PipelineError("github_token_missing")
        request = urllib.request.Request(
            f"https://api.github.com/repos/{REPOSITORY}/contents/{self.path}",
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "bani-vechi-publisher"},
            method=method)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code in (409, 422):
                raise PipelineError("ledger_concurrent_change") from None
            raise PipelineError("ledger_api_failed") from None
        except Exception:
            raise PipelineError("ledger_network_failed") from None

    def load(self):
        if self.local:
            self.state = json.loads(Path(self.path).read_text())
        else:
            response = self.api("GET")
            self.sha = response["sha"]
            self.state = json.loads(base64.b64decode(response["content"]))
        if self.state.get("schema") != 1:
            raise PipelineError("ledger_schema_invalid")
        return self.state

    def save(self):
        content = json.dumps(self.state, ensure_ascii=False, indent=2) + "\n"
        if self.local:
            path = Path(self.path)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(content)
            temporary.replace(path)
        else:
            response = self.api("PUT", {"message": "Record TikTok publication state [skip ci]",
                                       "content": base64.b64encode(content.encode()).decode(),
                                       "sha": self.sha, "branch": "main"})
            self.sha = response["content"]["sha"]


def request_key(request_id="", schedule="", now=None):
    now = now or datetime.now(ZoneInfo("Europe/Bucharest"))
    now = now.astimezone(ZoneInfo("Europe/Bucharest"))
    if schedule:
        hour = {"0 8 * * *": 8, "0 19 * * *": 19}.get(schedule)
        if hour is None:
            raise PipelineError("schedule_invalid")
        due = now.replace(hour=hour, minute=0, second=0, microsecond=0)
        if not 0 <= (now - due).total_seconds() <= 2 * 3600:
            raise PipelineError("schedule_stale")
        return f"schedule:{due.isoformat()}"
    identity = request_id or os.environ.get("GITHUB_RUN_ID", "")
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", identity):
        raise PipelineError("request_id_required")
    return "manual:" + identity


def unc_verified(coin):
    return (coin.get("condition") == "UNC"
            and bool(re.fullmatch(r"UNC|MS(?:6[0-9]|70)\+?", coin.get("grade", "")))
            and str(coin.get("condition_source", "")).startswith("https://")
            and bool(coin.get("condition_evidence")))


def reserve(state, catalog, key, mode, coin_id=""):
    if coin_id and not any(c["id"] == coin_id for c in catalog):
        raise PipelineError("requested_coin_not_in_catalog")
    existing = state["clips"].get(state["requests"].get(key))
    # An uncertain submission must be reconciled before any additional uploads.
    if any(clip["status"] in ("submitting", "needs_attention") for clip in state["clips"].values()) and not (existing and existing["status"] == "published"):
        raise PipelineError("publication_needs_reconciliation")
    if existing:
        if existing["status"] == "rejected":
            raise PipelineError("clip_rejected_by_user")
        if coin_id and existing["coin_id"] != coin_id:
            raise PipelineError("request_coin_mismatch")
        return existing
    if mode in ("publish", "prepare"):
        for clip in state["clips"].values():
            if clip["status"] == "ready" and (not coin_id or clip["coin_id"] == coin_id):
                state["requests"][key] = clip["coin_id"]
                return clip
    used = set(state["used_coin_ids"]) | set(state["clips"])
    for coin in catalog:
        if (not coin_id or coin["id"] == coin_id) and coin["id"] not in used and coin.get("reviewed") and coin.get("metal") in ("silver", "gold") and coin.get("country") == "Romania" and unc_verified(coin):
            clip = {"coin_id": coin["id"], "status": "reserved", "attempts": 0,
                    "created_at": datetime.now(ZoneInfo("Europe/Bucharest")).isoformat(),
                    "request_key": key, "sound": None, "post_url": None}
            state["clips"][coin["id"]] = clip
            state["requests"][key] = coin["id"]
            return clip
    raise PipelineError("coin_queue_exhausted")


def mark_rendered(state, clip):
    if clip["coin_id"] not in state["used_coin_ids"]:
        state["used_coin_ids"].append(clip["coin_id"])
    clip["status"] = "ready"


def begin_attempt(clip, limit=2):
    if clip["status"] in ("submitting", "needs_attention", "published"):
        raise PipelineError("publication_already_submitted")
    if clip["attempts"] >= limit:
        raise PipelineError("retry_limit_reached")
    clip["attempts"] += 1


def mark_submitting(clip):
    if clip["status"] != "ready":
        raise PipelineError("publication_not_ready")
    clip["status"] = "submitting"


def mark_published(state, clip, url):
    if not re.fullmatch(r"https://www\.tiktok\.com/@bani\.vechi1867/video/[0-9]+", url):
        raise PipelineError("publication_url_invalid")
    if clip["status"] != "submitting" or not clip.get("sound"):
        raise PipelineError("publication_not_submitted")
    clip.update(status="published", post_url=url,
                published_at=datetime.now(ZoneInfo("Europe/Bucharest")).isoformat())
    state["last_sound"] = clip["sound"]
    state["recent_post_sounds"] = [dict(clip["sound"], post_url=url)] + [
        item for item in state.get("recent_post_sounds", []) if item.get("post_url") != url][:2]

