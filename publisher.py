"""TikTok Studio UI adapter. All posting settings must be verified before submit."""
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import imageio_ffmpeg

from storage import PipelineError


UPLOAD = "https://www.tiktok.com/tiktokstudio/upload"
PROFILE = "https://www.tiktok.com/@bani.vechi1867"
LIBRARY = "https://www.tiktok.com/tiktokstudio/sound-library"
# Observed in @bani.vechi1867's Royalty-free sounds UI. The destination heading is
# revalidated on every run; this is not a claim that a particular song stays hot.
TRENDING_PLAYLIST = LIBRARY + "/playlist/7413307540370492177"


def verify_account(page):
    page.goto(UPLOAD, wait_until="domcontentloaded", timeout=60000)
    page.get_by_role("button", name=re.compile(r"^Select videos?$")).wait_for(timeout=45000)
    menu = page.locator('button[aria-haspopup="dialog"]')
    if menu.count() != 1:
        raise PipelineError("account_unverified")
    menu.click()
    profile = page.get_by_role("link", name="Profile", exact=True)
    profile.wait_for(timeout=15000)
    if (profile.get_attribute("href") or "").rstrip("/") not in (PROFILE, "/@bani.vechi1867"):
        raise PipelineError("account_mismatch")
    menu.click()


def normalized_sound_title(value):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", value).casefold() if c.isalnum())


def recent_sound_match(title, artist, music_id, recent):
    for sound in recent:
        if music_id and music_id in sound.get("music_ids", []):
            return True
        # Conservatively exclude matching titles even if the library changes
        # artist formatting or the uploaded track has an original-sound ID.
        if normalized_sound_title(title) == normalized_sound_title(sound["title"]):
            return True
    return False


def recent_post_sounds(context, state):
    from urllib.parse import urlparse, unquote
    page = context.new_page()
    studio = "https://www.tiktok.com/tiktokstudio/content"
    recent = []
    rows = page.locator('[data-tt="components_RowLayout_FlexRow"]').filter(
        has=page.locator('[data-tt="components_PostInfoCell_Container"]'))
    try:
        page.goto(studio, wait_until="domcontentloaded", timeout=60000)
        rows.first.wait_for(timeout=30000)
        indices = [i for i in range(rows.count()) if not rows.nth(i).get_by_test_id("Pin").count()][:3]
        if len(indices) != 3:
            raise PipelineError("recent_three_posts_unverified")
        for index in indices:
            detail = page
            try:
                with page.expect_popup(timeout=1500) as event:
                    rows.nth(index).get_by_test_id("ChartRise").click()
                detail = event.value
            except Exception:
                pass
            detail.wait_for_url(re.compile(r"https://www\.tiktok\.com/tiktokstudio/analytics/[0-9]+"), timeout=15000)
            address = analytics_post_url(detail.url)
            if detail is not page:
                detail.close()
            known = next((clip for clip in state["clips"].values() if clip.get("status") == "published" and clip.get("post_url") == address), None)
            view = context.new_page()
            try:
                view.goto(address, wait_until="domcontentloaded", timeout=60000)
                music = view.locator('a[href*="/music/"]')
                music.first.wait_for(timeout=30000)
                urls = music.evaluate_all("els => els.map(e=>e.href)")
                ids = [re.search(r"-([0-9]+)(?:\?|$)", u).group(1) for u in urls if re.search(r"-([0-9]+)(?:\?|$)", u)]
                if known:
                    title, artist = known["sound"]["title"], known["sound"]["artist"]
                else:
                    slug = unquote(urlparse(urls[0]).path.rsplit("/", 1)[-1])
                    title = re.sub(r"-[0-9]+$", "", slug).replace("-", " ")
                    artist = ""
                    if title.casefold().startswith("original sound"):
                        raise PipelineError("untracked_original_sound_unverified")
                recent.append({"post_url": address, "title": title, "artist": artist,
                               "music_ids": ids, "music_urls": urls})
            finally:
                view.close()
            page.goto(studio, wait_until="domcontentloaded", timeout=60000)
            rows.first.wait_for(timeout=30000)
        if len({s["post_url"] for s in recent}) != 3:
            raise PipelineError("recent_three_posts_unverified")
        return recent
    finally:
        page.close()


def regional_trend_verified(sound):
    return (sound.get("region") in ("Romania", "Global")
            and sound.get("region_label") == sound.get("region")
            and sound.get("regional_trend_confirmed") is True
            and str(sound.get("regional_source_page", "")).startswith("https://ads.tiktok.com/"))


def choose_music(page, previous, directory):
    if not isinstance(previous, list) or len(previous) != 3:
        raise PipelineError("recent_three_sounds_unverified")
    """Use the current Trending playlist inside the account's royalty-free library."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    page.goto(LIBRARY, wait_until="domcontentloaded", timeout=60000)
    try:
        page.get_by_text(re.compile(r"Use these sounds in your posts with no usage restrictions")).wait_for(timeout=30000)
    except Exception:
        raise PipelineError("royalty_free_library_notice_missing") from None
    try:
        playlist = page.get_by_role("img", name=re.compile(r"^Trending$", re.I))
        if playlist.count() == 0:
            playlist = page.get_by_text(re.compile(r"^Trending$", re.I))
        if playlist.count() == 1:
            playlist.click(timeout=30000)
        else:
            # Some account/viewport variants omit playlist cards but serve the
            # same official playlist page. Never substitute the general Hot list.
            page.goto(TRENDING_PLAYLIST, wait_until="domcontentloaded", timeout=60000)
    except Exception:
        # Fixed-schema counters only: no page text, HTML, account identifiers,
        # media URLs, screenshots, cookies, or browser storage.
        diagnostic = {
            "royalty_free_notice_confirmed": True,
            "trending_image_count": page.get_by_role("img", name=re.compile(r"^Trending$", re.I)).count(),
            "trending_text_count": page.get_by_text(re.compile(r"^Trending$", re.I)).count(),
            "playlist_link_count": page.locator('a[href*="/sound-library/playlist/"]').count(),
            "download_control_count": page.get_by_test_id("Download").count(),
        }
        (directory / "music-library.json").write_text(json.dumps(diagnostic, ensure_ascii=False, indent=2))
        raise PipelineError("trending_playlist_control_missing") from None
    try:
        page.get_by_text("Trending", exact=True).wait_for(timeout=30000)
    except Exception:
        raise PipelineError("trending_playlist_not_opened") from None
    for number in range(1, 11):
        rows = page.locator("div.css-19e6kyb").filter(has=page.get_by_test_id("Download"))
        rows.first.wait_for(timeout=30000)
        for index in range(rows.count()):
            row = rows.nth(index)
            lines = row.locator(".css-qx1l02").inner_text().splitlines()
            if len(lines) < 2:
                continue
            title, artist = lines[0].strip(), lines[1].strip()
            if recent_sound_match(title, artist, "", previous):
                continue
            timing = re.search(r"\b(\d{2}):(\d{2}):(\d{2})\b", row.inner_text())
            if not timing or sum(int(value) * scale for value, scale in zip(timing.groups(), (3600, 60, 1))) < 8:
                continue
            try:
                with page.expect_download(timeout=12000) as event:
                    row.get_by_test_id("Download").click()
                download = event.value
                if download.failure():
                    continue
                target = directory / "sound.mp4"
                download.save_as(str(target))
                if target.stat().st_size < 1000:
                    continue
            except Exception:
                # Continue beyond the first three choices, including other pages.
                continue
            evidence = {"title": title, "artist": artist, "playlist": "Trending",
                        "region": "unverified", "regional_trend_confirmed": False,
                        "excluded_recent_sounds": previous,
                        "eligible_library": "TikTok Studio Royalty-free sounds",
                        "source_page": page.url,
                        "checked_at": datetime.now(timezone.utc).isoformat()}
            page.screenshot(path=str(directory / "music-evidence.png"), full_page=True)
            (directory / "music.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2))
            return target, evidence
        if number == 10:
            break
        # Page-number controls in the observed Trending list; no API calls.
        control = page.get_by_text(str(number + 1), exact=True)
        if control.count() != 1:
            break
        before = rows.first.inner_text()
        control.click()
        page.wait_for_function("old => document.querySelector('div.css-19e6kyb')?.innerText !== old", arg=before, timeout=15000)
    raise PipelineError("eligible_trending_sound_unavailable")


def add_music(video, sound, target):
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(video),
               "-i", str(sound), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
               "-c:a", "aac", "-b:a", "192k", "-t", "8", "-movflags", "+faststart", str(target)]
    result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if result.returncode != 0:
        raise PipelineError("sound_mux_failed")
    return Path(target)


def control(page, pattern, optional=False):
    regex = re.compile(pattern, re.I)
    for kind in ("checkbox", "switch"):
        match = page.get_by_role(kind, name=regex)
        if match.count() == 1:
            return match
    match = page.get_by_label(regex)
    if match.count() == 1:
        return match
    # Some TikTok switches have adjacent text but no accessible name. Resolve
    # only an unambiguous nearby native/ARIA control, never a page-wide index.
    labels = page.get_by_text(regex, exact=True)
    if labels.count() == 1:
        parent = labels
        for _ in range(4):
            parent = parent.locator("xpath=..")
            match = parent.locator('input[type="checkbox"], [role="checkbox"], [role="switch"]')
            if match.count() == 1:
                return match
            if match.count() > 1:
                break
    if optional:
        return None
    raise PipelineError("required_setting_not_found")


def toggle(item, value):
    if item.evaluate("el => el.tagName === 'INPUT' && (el.type === 'checkbox' || el.getAttribute('role') === 'switch')"):
        if item.evaluate("el => el.checked") != value:
            label = item.locator("xpath=ancestor::label[1]")
            if item.get_attribute("role") == "switch":
                item.locator("xpath=..").click()
            elif label.count() == 1 and label.is_visible():
                label.click()
            else:
                # TikTok overlays its native input with a styled checkbox.
                # Click only the unique local row containing that input and
                # its visible label; never force-click an obscured input.
                parent = item
                clicked = False
                for _ in range(4):
                    parent = parent.locator("xpath=..")
                    inputs = parent.locator('input[type="checkbox"], input[role="switch"]')
                    if inputs.count() > 1:
                        break
                    if inputs.count() == 1 and parent.inner_text().strip() and parent.is_visible():
                        parent.click()
                        clicked = True
                        break
                if not clicked:
                    item.click()
        from playwright.sync_api import expect
        try:
            expect(item).to_be_checked(checked=value, timeout=5000)
        except AssertionError:
            raise PipelineError("setting_state_unverified") from None
    elif item.get_attribute("role") in ("switch", "checkbox"):
        current = item.get_attribute("aria-checked")
        if current not in ("true", "false"):
            raise PipelineError("setting_state_unverified")
        if (current == "true") != value:
            item.click()
        if item.get_attribute("aria-checked") != str(value).lower():
            raise PipelineError("setting_state_unverified")
    else:
        item.set_checked(value)
        if item.evaluate("el => el.checked") != value:
            raise PipelineError("setting_state_unverified")


def validate_description(description):
    if not isinstance(description, str) or len(description) > 2200:
        raise PipelineError("description_invalid")
    if re.search(r"(?:\+?\d[\s().-]*){9,}", description):
        raise PipelineError("phone_number_in_description")
    return description


def _upload_and_configure(page, video, directory, description=""):
    description = validate_description(description)
    page._upload_phase = "open_upload"
    page.goto(UPLOAD, wait_until="domcontentloaded", timeout=60000)
    page._upload_phase = "select_file"
    with page.expect_file_chooser(timeout=15000) as event:
        page.get_by_role("button", name=re.compile(r"^Select videos?$")).click()
    event.value.set_files(str(video))
    # This integration is deliberately conservative: changed or inaccessible
    # controls fail before publication and require an adapter update.
    post = page.get_by_role("button", name="Post", exact=True)
    page._upload_phase = "wait_post_button"
    post.wait_for(state="visible", timeout=180000)
    page._upload_phase = "dismiss_onboarding"
    # Onboarding can appear after the Post button, so wait for the observed
    # prompt instead of taking a single early count of the controls.
    got_it = page.get_by_role("button", name="Got it", exact=True)
    try:
        got_it.wait_for(state="visible", timeout=8000)
    except Exception:
        pass
    if got_it.count() == 1 and got_it.is_visible():
        got_it.click()
    turn_on = page.get_by_role("button", name="Turn on", exact=True)
    cancel = page.get_by_role("button", name="Cancel", exact=True)
    try:
        turn_on.wait_for(state="visible", timeout=5000)
    except Exception:
        pass
    if turn_on.count() == 1 and turn_on.is_visible() and cancel.count() == 1 and cancel.is_visible():
        # Decline the optional feature, never consent to unknown terms.
        cancel.click()
    caption = page.locator('[contenteditable="true"]').filter(visible=True)
    if caption.count() != 1:
        raise PipelineError("description_field_unverified")
    page._upload_phase = "caption_click"
    try:
        caption.click(timeout=3000)
    except Exception:
        if got_it.count() == 1 and got_it.is_visible():
            got_it.click()
        if turn_on.count() == 1 and turn_on.is_visible() and cancel.count() == 1 and cancel.is_visible():
            cancel.click()
        caption.click()
    page._upload_phase = "caption_select_all"
    caption.press("ControlOrMeta+A")
    page._upload_phase = "caption_delete"
    caption.press("Backspace")
    if description:
        caption.fill(description)
    # Rich editors retain invisible caret markers after clearing. Visible text
    # must still be empty; never accept the automatically inserted file name.
    page.wait_for_timeout(500)
    remaining = caption.inner_text().translate(dict.fromkeys(map(ord, "\u200b\ufeff\u2060"))).strip()
    if remaining != description:
        error = PipelineError("description_not_verified")
        error.diagnostic = {"caption_length": len(remaining),
                            "caption_codepoints": [ord(c) for c in remaining[:40]]}
        raise error
    page._upload_phase = "expand_options"
    for label in ("Show more", "More options"):
        more = page.get_by_text(label, exact=True)
        if more.count() == 1 and more.is_visible():
            more.click()
    page._upload_phase = "verify_privacy"
    privacy = page.get_by_role("button", name="Everyone", exact=True)
    if privacy.count() != 1:
        page._upload_phase = "verify_privacy"
    privacy = page.get_by_role("combobox").filter(has_text=re.compile(r"Everyone|Public"))
    if privacy.count() != 1:
        # Select the public choice only from a labelled privacy control.
        menu = page.get_by_label(re.compile(r"Who can (watch|view)|Visibility", re.I))
        if menu.count() != 1:
            raise PipelineError("public_visibility_unverified")
        menu.click()
        option = page.get_by_role("option", name=re.compile(r"^Everyone$|^Public$"))
        if option.count() != 1:
            raise PipelineError("public_visibility_unverified")
        option.click()
        if not re.search(r"Everyone|Public", menu.inner_text()):
            raise PipelineError("public_visibility_unverified")
    page._upload_phase = "disable_content_reuse"
    reuse = control(page, r"(?:Allow )?Reuse of content", optional=True)
    if reuse is not None:
        # TikTok's current unified control disables both Duet and Stitch.
        toggle(reuse, False)
    else:
        page._upload_phase = "disable_duet"
        toggle(control(page, r"Duet"), False)
        page._upload_phase = "disable_stitch"
        toggle(control(page, r"Stitch"), False)
    page._upload_phase = "disclose_promotion"
    toggle(control(page, r"Disclose (post|commercial) content|Content disclosure|Disclose promotional content"), True)
    page._upload_phase = "select_own_brand"
    toggle(control(page, r"Your brand|Your own brand"), True)
    third_party = control(page, r"Branded content|Third.party brand", optional=True)
    if third_party is not None:
        toggle(third_party, False)
    page._upload_phase = "spark_ads"
    spark = "not_available"
    authorization = control(page, r"Ad authorization|Ads authorization", optional=True)
    if authorization is not None:
        toggle(authorization, True)
        days = page.get_by_text("365 days", exact=True)
        if days.count() == 1 and days.is_visible():
            days.click()
            spark = "365_days_option_selected_unverified"
        else:
            # Never claim a year-long authorization without a confirmed duration.
            spark = "duration_requires_review"
    settings = {"visibility": "Everyone", "description": description, "duet": False,
                "stitch": False, "promotional_content": True, "brand": "Your brand",
                "spark_ads": spark}
    page.screenshot(path=str(Path(directory) / "upload-settings.png"), full_page=True)
    return post, settings



def upload_and_configure(page, video, directory, description=""):
    try:
        return _upload_and_configure(page, video, directory, description)
    except Exception as error:
        # Collect only UI control labels and states, never input values, storage,
        # cookies, network requests, page HTML, or browser exception arguments.
        diagnostic = {"upload_phase": getattr(page, "_upload_phase", "unknown"),
                      "pointer_interception": "intercepts pointer events" in str(error),
                      "element_not_visible": "not visible" in str(error)}
        try:
            diagnostic["switch_markup"] = page.locator('input[role="switch"]').evaluate_all("els => els.slice(0,3).map(e => e.parentElement.outerHTML.slice(0,3000))")
            diagnostic["editors"] = page.locator('[contenteditable="true"]').evaluate_all("els => els.map(e => ({tag:e.tagName,role:e.getAttribute('role'),visible:!!e.getClientRects().length}))")
            diagnostic["dialogs"] = page.get_by_role("dialog").all_inner_texts()
            diagnostic["controls"] = page.locator('button, [role="button"], [role="checkbox"], [role="switch"], [role="combobox"], input[type="checkbox"]').evaluate_all("""els => els.filter(e => e.getClientRects().length).slice(0, 50).map(e => ({tag:e.tagName,type:e.type,nativeChecked:e.checked,className:e.className,role:e.getAttribute('role'),text:(e.innerText||'').slice(0,120),label:e.getAttribute('aria-label'),checked:e.getAttribute('aria-checked'),disabled:e.disabled===true,context:(e.closest('label')?.innerText||e.parentElement?.parentElement?.parentElement?.parentElement?.innerText||'').slice(0,500)}))""")
        except Exception:
            diagnostic["controls_unavailable"] = True
        safe = error if isinstance(error, PipelineError) else PipelineError("upload_control_operation_failed")
        safe.diagnostic = diagnostic
        raise safe from None


def analytics_post_url(address):
    from urllib.parse import urlparse
    parsed = urlparse(address)
    if parsed.scheme != "https" or parsed.netloc != "www.tiktok.com":
        raise PipelineError("analytics_post_identity_unverified")
    match = re.fullmatch(r"/tiktokstudio/analytics/([0-9]{15,25})/?", parsed.path)
    if not match:
        raise PipelineError("analytics_post_identity_unverified")
    return PROFILE + "/video/" + match.group(1)


def existing_posts(context):
    page = context.new_page()
    studio = "https://www.tiktok.com/tiktokstudio/content"
    identifiers = set()
    rows = page.locator('[data-tt="components_RowLayout_FlexRow"]').filter(
        has=page.locator('[data-tt="components_PostInfoCell_Container"]'))
    try:
        page.goto(studio, wait_until="domcontentloaded", timeout=60000)
        try:
            rows.first.wait_for(timeout=10000)
        except Exception:
            if (rows.count() == 0 and page.get_by_text("No posts yet", exact=True).is_visible()
                    and page.get_by_role("button", name="Upload first video", exact=True).is_visible()):
                return set()
            raise
        count = min(rows.count(), 7)
        if count < 1:
            raise PipelineError("existing_posts_unverified")
        for index in range(count):
            detail = page
            try:
                with page.expect_popup(timeout=1500) as event:
                    rows.nth(index).get_by_test_id("ChartRise").click()
                detail = event.value
            except Exception:
                # This UI normally opens analytics in the same tab.
                pass
            detail.wait_for_url(re.compile(r"https://www\.tiktok\.com/tiktokstudio/analytics/[0-9]+"), timeout=15000)
            identifiers.add(analytics_post_url(detail.url))
            if detail is not page:
                detail.close()
            page.goto(studio, wait_until="domcontentloaded", timeout=60000)
            rows.first.wait_for(timeout=30000)
        if len(identifiers) != count:
            raise PipelineError("existing_posts_identity_ambiguous")
        return identifiers
    except Exception as error:
        safe = error if isinstance(error, PipelineError) else PipelineError("existing_posts_unverified")
        safe.diagnostic = {"post_list_path": page.url.split("?")[0],
                           "identified_posts": len(identifiers),
                           "visible_rows": rows.count()}
        raise safe from None
    finally:
        page.close()


def submit_and_verify(page, context, post, baseline, before_submit, expected_duration=8):
    if not post.is_enabled():
        raise PipelineError("post_button_disabled")
    # This durable write must finish BEFORE the consequential click.
    before_submit()
    post.click()
    # TikTok may show a non-binding publish confirmation. Never accept Terms or
    # sign an agreement automatically in a dialog.
    dialog = page.get_by_role("dialog")
    if dialog.count() and dialog.is_visible():
        text = dialog.inner_text().lower()
        if any(word in text for word in ("terms of", "agreement", "license agreement")):
            raise PipelineError("manual_agreement_required")
        confirm = dialog.get_by_role("button", name=re.compile(r"^Post$|^Post now$"))
        if confirm.count() == 1:
            confirm.click()
    success = page.get_by_text(re.compile(r"Your video (is being|has been) uploaded|Your video (has been )?posted|Manage (your )?posts", re.I))
    try:
        success.first.wait_for(timeout=60000)
    except Exception:
        if "/tiktokstudio/content" not in page.url:
            raise PipelineError("publication_confirmation_missing") from None
    for _ in range(3):
        current = existing_posts(context)
        new = current - baseline
        if len(new) == 1:
            url = new.pop()
            check = context.new_page()
            try:
                check.goto(url, wait_until="domcontentloaded", timeout=60000)
                media = check.locator("video").first
                media.wait_for(timeout=30000)
                check.wait_for_function("() => document.querySelector('video')?.duration > 0", timeout=30000)
                duration = media.evaluate("el => el.duration")
                if abs(duration - expected_duration) > 0.5:
                    raise PipelineError("published_video_duration_mismatch")
                return url
            finally:
                check.close()
        if len(new) > 1:
            raise PipelineError("publication_identity_ambiguous")
        page.wait_for_timeout(3000)
    raise PipelineError("published_video_not_visible")

