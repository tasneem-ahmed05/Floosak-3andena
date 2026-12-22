import json
import re
import secrets
from flask import Flask, render_template, request, abort, redirect
from itsdangerous import URLSafeSerializer, BadSignature
from router import ROOT, departments, validate, predict, bundle
from language import translate

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16384
sign = URLSafeSerializer(secrets.token_bytes(32))
categories = {
    "cards": (
        "Cards",
        "Card Support",
        "Get help with card delivery, activation, and PIN issues.",
    ),
    "transfers": (
        "Transfers",
        "Transfer Support",
        "Find guidance on transfer status, fees, timing and receiving money.",
    ),
    "atm": (
        "ATM & Cash",
        "ATM & Cash",
        "Find guidance for cash withdrawals, ATM problems and cash deposits.",
    ),
    "payments": (
        "Payments",
        "Payment Support",
        "Get help with payments, charges, refunds and digital wallets.",
    ),
    "security": (
        "Security",
        "Security Center",
        "Find guidance for suspicious activity and account security concerns.",
    ),
    "digital": (
        "Digital Banking",
        "Digital Banking",
        "Get help with account details, top-ups, currencies and app features.",
    ),
}


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


issues = {x["intent"]: x for x in read("intent-ui-map.json")}
steps = read("guidance.json")
assert len(issues) == 77 and issues.keys() == steps.keys() == departments.keys() == set(
    bundle["classifier"].classes_
) == set(read("banking_data/categories.json"))
assert all(x["uiCategory"] in categories for x in issues.values())


@app.get("/")
@app.get("/help")
@app.get("/about")
@app.get("/clarify")
@app.get("/services")
@app.get("/solution")
@app.get("/services/<category>")
def page(category=None):
    route = request.path.strip("/") or "home"
    intent = None
    predicted = False
    if category and category not in categories:
        abort(404)
    if route == "solution":
        intent = request.args.get("issue")
        if "result" in request.args:
            try:
                intent = sign.loads(request.args["result"])
                predicted = True
            except BadSignature:
                return redirect("/help")
        if intent not in issues:
            return redirect("/help")
        category = issues[intent]["uiCategory"]
    return render_template(
        "site.html",
        route=route,
        cat=category,
        cats=categories,
        issues=issues,
        issue=issues.get(intent),
        steps=steps.get(intent),
        team=departments.get(intent),
        predicted=predicted,
    )


@app.post("/analyze")
def analyze():
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400)
    try:
        text = data.get("text")
        validate(text)
        previous = data.get("previous", "")
        if previous:
            validate(previous)
        arabic = bool(re.search("[ء-ي]", text))
        query = translate(text)
        if not query or not re.search("[a-zA-Z]", query):
            return dict(clarify=True, unsupported=True)
        prior = translate(previous) if previous else ""
        if (
            prior
            and len(query.split()) <= 4
            and not re.search(r"card|transfer|phone|atm|payment", query, re.I)
        ):
            query = prior + " " + query
        intent = predict(query)
        if intent is None:
            return dict(clarify=True, translation=query if arabic else "")
        return dict(
            label=issues[intent]["label"],
            url="/solution?result=" + sign.dumps(intent),
            translation=query if arabic else "",
        )
    except ValueError as e:
        return dict(error=str(e)), 400
    except Exception:
        app.logger.error("Inference unavailable")
        return dict(
            error="Analysis unavailable. Please retry or browse services. / التحليل غير متاح الآن"
        ), 503


if __name__ == "__main__":
    from waitress import serve

    print("http://127.0.0.1:8000", flush=True)
    serve(app, host="127.0.0.1", port=8000)
