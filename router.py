"""Web adapter for the exported MiniLM + logistic regression bundle."""

import os
import re
from pathlib import Path
from functools import lru_cache

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parent
bundle = joblib.load(ROOT / "banking_intent_router.joblib")
cfg = bundle["configuration"]
departments = bundle["intent_to_department"]


def validate(text):
    if (
        not isinstance(text, str)
        or not re.search("[a-zA-Zء-ي]", text)
        or len(text) > cfg["maximum_query_characters"]
    ):
        raise ValueError(
            "Describe your issue in up to 1,000 characters. / اكتب وصفًا مختصرًا للمشكلة"
        )
    if re.search(
        cfg["sensitive_input_pattern"], text, cfg["sensitive_input_pattern_flags"]
    ) or re.search(
        r"(?:\d[\s.-]*){4}|(?:كلمة السر|الرقم السري|رمز التحقق|الباسورد|otp|password|pin|passcode)\s*(?:هو|هي|:|=|is\b)\s*\S+",
        text,
        re.I,
    ):
        raise ValueError(
            "Remove private details and codes. / احذف البيانات الشخصية والأكواد"
        )


@lru_cache
def encoder():
    if os.getenv("FLOOS_ENCODER") == "original":
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(
            bundle["transformer_model_id"],
            revision=bundle["transformer_revision"],
            device="cpu",
            trust_remote_code=False,
            model_kwargs={"use_safetensors": True},
        )
    import onnxruntime as ort
    from tokenizers import Tokenizer

    ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    tok = Tokenizer.from_file(str(ROOT / "encoder/tokenizer.json"))
    tok.no_truncation()
    tok.no_padding()
    return tok, ort.InferenceSession(
        str(ROOT / "encoder/model.onnx"), options, providers=["CPUExecutionProvider"]
    )


def embed(text):
    model = encoder()
    if isinstance(model, tuple):
        tokenizer, session = model
        tokens = tokenizer.encode(text)
        if len(tokens.ids) > 256:
            raise ValueError("Please shorten your question.")
        data = dict(
            input_ids=tokens.ids,
            attention_mask=tokens.attention_mask,
            token_type_ids=tokens.type_ids,
        )
        # One unpadded sequence, so all tokens participate in mean pooling.
        hidden = session.run(
            None, {k: np.array([v], dtype=np.int64) for k, v in data.items()}
        )[0]
        mean = hidden.mean(axis=1)
        return mean / np.linalg.norm(mean, axis=1, keepdims=True)
    if len(model.tokenizer(text, truncation=False)["input_ids"]) > model.max_seq_length:
        raise ValueError("Please shorten your question.")
    return model.encode([text], **cfg["encoding_options"])


def predict(text):
    text = " ".join(text.split())
    validate(text)
    classifier = bundle["classifier"]
    scores = classifier.predict_proba(embed(text))[0]
    i = int(scores.argmax())
    if scores[i] > bundle["confidence_threshold"]:
        return str(classifier.classes_[i])
