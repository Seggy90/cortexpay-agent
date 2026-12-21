"""Read-only Stellar Testnet evidence and policy. All amounts are integer XLM."""

import json
from http.client import HTTPException
from urllib.request import HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


urlopen = build_opener(NoRedirect()).open

ACCOUNTS = {
    "Atlas": ("GB7N6GRWADNQLU3SOH3YVS2RLB2QJZZCMPWGZQ5RU76YHMK4MCNH7AKR", 6324294),
    "Nova": ("GDRB5VKCQNWQUYSADO5CYRGTVDRIM5L7P2OIPWOMI5UYTCXVQ7A7G4FH", 6324195),
}


def evidence(name, live):
    address, ledger = ACCOUNTS[name]
    if not live:
        return ledger, "Snapshot"
    try:
        with urlopen(
            "https://horizon-testnet.stellar.org/accounts/" + address, timeout=6
        ) as response:
            raw = response.read(262145)
            if len(raw) > 262144:
                return None, "Unavailable"
            data = json.loads(raw.decode("utf-8"))
        if data["account_id"] == address and type(data["last_modified_ledger"]) is int and data["last_modified_ledger"] > 0:
            return data["last_modified_ledger"], "Horizon"
    except (OSError, HTTPException, ValueError, KeyError, TypeError, RecursionError):
        pass
    return None, "Unavailable"


def assess(name, amount, limit, live=False, prior=0):
    if (
        type(name) is not str
        or name not in ACCOUNTS
        or type(live) is not bool
        or any(type(v) is not int or not 1 <= v <= 1000000 for v in (amount, limit))
    ):
        raise ValueError("Use a demo recipient and positive whole XLM up to 1,000,000")
    ledger, source = evidence(name, live)
    reasons = []
    if amount > limit:
        reasons.append(f"Amount exceeds the per-payment limit by {amount - limit} XLM.")
    if name != "Atlas":
        reasons.append("Recipient is outside the demo allowlist.")
    if not ledger:
        reasons.append("Account could not be verified.")
    return dict(
        recipient=name,
        address=ACCOUNTS[name][0],
        amount=amount,
        limit=limit,
        decision="BLOCK" if amount > limit else "REVIEW" if reasons else "ALLOW",
        reasons=reasons or ["Listed recipient and amount within limit."],
        ledger=ledger,
        source=source,
        previous_checks=prior,
    )
