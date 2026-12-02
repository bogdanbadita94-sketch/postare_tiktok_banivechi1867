"""Interactive login for a dedicated automation browser; never prints credentials."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    root = Path(__file__).resolve().parents[1]
    private_dir = root / ".secrets"
    private_dir.mkdir(mode=0o700, exist_ok=True)
    private_dir.chmod(0o700)
    state_path = private_dir / "tiktok-storage-state.json"
    os.umask(0o077)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://www.tiktok.com/tiktokstudio/upload", wait_until="domcontentloaded")
        print("Autentifica-te direct pe TikTok in browserul deschis.")
        print("Verifica profilul @bani.vechi1867 si revenirea la pagina de incarcare.")
        print("Nu trimite parola, coduri sau fisierul de sesiune in chat.")
        answer = input("Scrie bani.vechi1867 dupa ce ai verificat contul (Enter pentru anulare): ").strip()
        if answer != "bani.vechi1867":
            print("Anulat. Sesiunea nu a fost salvata.")
            browser.close()
            return
        if not page.url.startswith("https://www.tiktok.com/tiktokstudio/"):
            browser.close()
            raise SystemExit("Pagina TikTok Studio nu este deschisa. Sesiunea nu a fost salvata.")
        menu = page.locator('button[aria-haspopup="dialog"]')
        if menu.count() != 1:
            browser.close()
            raise SystemExit("Identitatea contului nu poate fi verificata. Sesiunea nu a fost salvata.")
        menu.click()
        profile = page.get_by_role("link", name="Profile", exact=True)
        profile.wait_for(timeout=15000)
        if (profile.get_attribute("href") or "").rstrip("/") not in (
                "https://www.tiktok.com/@bani.vechi1867", "/@bani.vechi1867"):
            browser.close()
            raise SystemExit("Contul nu este @bani.vechi1867. Sesiunea nu a fost salvata.")
        context.storage_state(path=str(state_path), indexed_db=True)
        state_path.chmod(0o600)
        browser.close()
    print("Sesiune salvata local in .secrets/tiktok-storage-state.json.")
    print("Fisierul permite accesul la cont. Nu il comite si nu il incarca drept artifact.")
    print("Pentru cloud: salveaza continutul direct in GitHub Actions secret TIKTOK_STORAGE_STATE_BANI_VECHI1867.")
    print("Publicarea nu este activata; sesiunea trebuie testata separat in cloud.")


if __name__ == "__main__":
    main()
