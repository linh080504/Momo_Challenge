from ...kit import pii_mask
from ...privacy.entities import URL
from ..contract import AnalyzerError, DISCLAIMER, LABELS
from ..providers.speech import read_speech
from .rules import match_rules

ALERT_THRESHOLD = 60


def scrub(text):
    return pii_mask.mask_text(URL.sub("[URL]", text))["masked"]


def check_call(data, store, signer, settings):
    if data.audio_base64 is not None and data.text.strip():
        raise AnalyzerError(422, "Chọn một đoạn ghi âm hoặc nhập lời thoại.")
    transcript = data.text.strip()
    if data.audio_base64 is not None:
        try:
            transcript = read_speech(data.audio_base64, settings)
        except AnalyzerError as exc:
            if exc.status != 422 or exc.message != "Chưa nhận dạng được lời nói trong bản ghi.":
                raise
    if not transcript and data.audio_base64 is None:
        raise AnalyzerError(422, "Hãy nhập lời thoại hoặc gửi đoạn ghi âm.")

    keys = {}
    metadata = []
    caller = data.caller.strip()
    if caller:
        recognized = pii_mask.mask_text(caller)["mapping"]
        if not pii_mask.PHONE.fullmatch(caller) or len(recognized) != 1:
            raise AnalyzerError(422, "Hãy nhập số di động Việt Nam để đối chiếu.")
        token, number = next(iter(recognized.items()))
        if not token.startswith("[PHONE_"):
            raise AnalyzerError(422, "Hãy nhập số di động Việt Nam để đối chiếu.")
        keys[signer.digest("PHONE", number)] = "PHONE"
        confirmed = store.matches(keys)
        metadata.append({
            "label": "Số gọi đến", "value": "••••" + number[-4:], "status": "signal" if confirmed else "observed",
            "detail": "Trùng hồ sơ đã được chuyên viên duyệt. Số hiển thị vẫn có thể bị giả mạo."
            if confirmed else "Chưa thấy trùng hồ sơ đã duyệt.",
        })
    else:
        confirmed = False
    if data.elapsed_seconds is not None:
        metadata.append({"label": "Thời gian phiên", "value": f"{data.elapsed_seconds} giây", "status": "observed"})
    if data.calls_last_hour is not None:
        metadata.append({"label": "Số lần gọi trong 1 giờ", "value": str(data.calls_last_hour), "status": "observed",
                         "detail": "Số liệu do bạn cung cấp."})

    rolling_text = " ".join((data.context + " " + transcript).split())
    findings = [(rule, quote) for rule, quote in match_rules(rolling_text) if rule.points > 0]
    evidence = [{"source": "rules", "finding": rule.finding, "weight": rule.points} for rule, _ in findings]
    if confirmed:
        evidence.insert(0, {"source": "internal_blacklist", "finding": metadata[0]["detail"], "weight": 60})
    strongest = {}
    for rule, _ in findings:
        strongest[rule.tactic] = max(rule.points, strongest.get(rule.tactic, 0))
    score = min(100, sum(strongest.values()) + (60 if confirmed else 0))
    risk = "high" if score >= ALERT_THRESHOLD else "medium" if score >= 35 else "uncertain"
    scenario = next((rule.scenario for rule, _ in findings if rule.scenario), None)
    result = {
        "transcript": scrub(transcript), "metadata": metadata, "threshold": ALERT_THRESHOLD,
        "risk_level": risk, "risk_score": score, "scenario_group": scenario.split(".")[0] if scenario else None,
        "summary": LABELS[risk], "ai_disclaimer": DISCLAIMER, "evidence": evidence,
        "red_flags": [{"quote": scrub(quote), "reason": rule.finding} for rule, quote in findings[:5]],
    }
    return {"result": result, "keys": keys, "inputs": ["audio"] if data.audio_base64 is not None else ["text"]}
