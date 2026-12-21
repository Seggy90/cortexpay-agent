"""Explicit CI checks; no wallet credentials and no transaction submission."""
import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def integration():
    from agent import analyze, database
    from openminion import __version__
    assert __version__ == "0.1.27", __version__
    report = analyze("Nova", 150, 100, False)
    assert report["decision"] == "BLOCK"
    assert report["tool_seconds"], "No actual READ_ONLY tool invocation"
    assert report["comment"].strip() and report["run"] and report["session"]
    assert report["aligned"] and report["action"] == "Reduce the amount", "Model draft does not match policy"
    with database() as db:
        saved = db.execute("SELECT report, approved FROM checks WHERE id=?", (report["session"],)).fetchone()
    assert saved and json.loads(saved[0])["decision"] == "BLOCK" and saved[1] == 0
    print("Real OpenMinion + local Qwen: tool-backed BLOCK, aligned draft, saved report; closure =", report["closure"])


def stellar():
    from policy import ACCOUNTS, assess
    base = "https://horizon-testnet.stellar.org"
    def read(path):
        with urlopen(base + path, timeout=15) as response:
            return json.load(response)
    root = read("/")
    assert root["network_passphrase"] == "Test SDF Network ; September 2015"
    verified = 0
    for name, (address, _) in ACCOUNTS.items():
        try:
            account = read("/accounts/" + address)
        except HTTPError as exc:
            if exc.code != 404:
                raise
            report = assess(name, 1, 100, True)
            assert report["source"] == "Unavailable" and report["decision"] == "REVIEW"
            print(name, "testnet account absent; fail-closed REVIEW verified")
            continue
        assert account["account_id"] == address
        assert type(account["last_modified_ledger"]) is int and account["last_modified_ledger"] > 0
        assert isinstance(account["balances"], list)
        assert any(b.get("asset_type") == "native" and isinstance(b.get("balance"), str) for b in account["balances"])
        transactions = read("/accounts/" + address + "/transactions?limit=1&order=desc")
        assert isinstance(transactions["_embedded"]["records"], list)
        report = assess(name, 1, 100, True)
        assert report["source"] == "Horizon" and report["ledger"] > 0
        assert report["decision"] == ("ALLOW" if name == "Atlas" else "REVIEW")
        verified += 1
        print(name, "live Horizon account, native balance and transaction list read verified")
    assert verified > 0, "No demo accounts exist on Testnet; refresh public account fixtures before claiming live evidence"


def browser():
    from http.server import ThreadingHTTPServer
    from app import Handler
    from agent import database
    from playwright.sync_api import sync_playwright, expect
    # Synthetic review fixture: exercises real SQLite/HTTP acknowledgment, not live ledger evidence.
    review = dict(session="ci-review", recipient="Nova", amount=50, limit=100,
                  decision="REVIEW", reasons=["CI fixture"], ledger=1, source="Horizon",
                  previous_checks=0, sdk="0.1.27", tool_seconds=[0.1], seconds=1,
                  comment="Fixture", aligned=True, action="Verify recipient", closure="Returned")
    with database() as db:
        db.execute("INSERT INTO checks(id,recipient,report) VALUES(?,?,?)",
                   (review["session"], review["recipient"], json.dumps(review)))
    with ThreadingHTTPServer(("127.0.0.1", 8794), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                chromium = p.chromium.launch()
                page = chromium.new_page(accept_downloads=True)
                page.set_default_timeout(15000)
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.goto("http://127.0.0.1:8794/")
                expect(page.locator("#decision")).to_have_text("REVIEW")
                expect(page.locator("#approve")).to_be_visible()
                page.locator("#approve").click()
                expect(page.locator("#meta")).to_contain_text("Reviewed")
                expect(page.locator("#approve")).to_be_hidden()
                assert page.evaluate("""async () => (await fetch('/approve', {method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify({session:'ci-review'})})).status""") == 400
                page.locator("#amount").fill("0")
                assert not page.locator("#amount").evaluate("(el) => el.checkValidity()")
                page.locator("#run").click()
                expect(page.locator("#decision")).to_have_text("REVIEW")
                page.locator("#amount").fill("150")
                page.locator("#run").click()
                expect(page.locator("#decision")).to_have_text("BLOCK", timeout=360000)
                expect(page.locator("#status")).to_contain_text("No payment sent.", timeout=15000)
                expect(page.locator("#approve")).to_be_hidden()
                with page.expect_download() as download:
                    page.locator("#export").click()
                exported = json.loads(Path(download.value.path()).read_text())
                assert exported["decision"] == "BLOCK" and exported["tool_seconds"]
                # Exercise failure recovery independently of model availability.
                page.route("**/run", lambda route: route.fulfill(
                    status=503, json={"error": "Service unavailable"}))
                page.locator("#run").click()
                expect(page.locator("#decision")).to_have_text("Analysis failed")
                expect(page.locator("#export")).to_be_disabled()
                expect(page.locator("#approve")).to_be_hidden()
                expect(page.locator("#run")).to_be_enabled()
                page.locator("#log button").first.click()
                expect(page.locator("#decision")).to_have_text("BLOCK")
                expect(page.locator("#export")).to_be_enabled()
                print("Chromium: failure state and history recovery verified")
                assert not errors, errors
                chromium.close()
        finally:
            server.shutdown()
            thread.join(5)
    print("Chromium: form validation, real model-backed BLOCK, JSON export, review acknowledgment and duplicate rejection passed")


if __name__ == "__main__":
    checks = {"integration": integration, "stellar": stellar, "browser": browser}
    with tempfile.TemporaryDirectory(prefix="cortexpay-ci-") as tmp:
        os.chdir(tmp)
        checks[sys.argv[1]]()
