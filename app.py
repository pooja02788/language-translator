import string
import time

from flask import Flask, render_template, request
from deep_translator import GoogleTranslator, MyMemoryTranslator

app = Flask(__name__)

MAX_CHARS = 500

# Language name -> code (so the dropdown can send either "Tamil" or "ta")
LANGS = {
    "english": "en", "tamil": "ta", "hindi": "hi", "telugu": "te",
    "malayalam": "ml", "kannada": "kn", "french": "fr", "spanish": "es",
    "german": "de", "italian": "it", "japanese": "ja", "korean": "ko",
    "chinese": "zh-CN", "arabic": "ar", "russian": "ru", "portuguese": "pt",
    "bengali": "bn", "marathi": "mr", "gujarati": "gu", "urdu": "ur",
}

# MyMemory (backup service) needs region-style codes
MYMEMORY = {
    "en": "en-GB", "ta": "ta-IN", "hi": "hi-IN", "te": "te-IN",
    "ml": "ml-IN", "kn": "kn-IN", "fr": "fr-FR", "es": "es-ES",
    "de": "de-DE", "it": "it-IT", "ja": "ja-JP", "ko": "ko-KR",
    "zh-CN": "zh-CN", "ar": "ar-SA", "ru": "ru-RU", "pt": "pt-PT",
    "bn": "bn-IN", "mr": "mr-IN", "gu": "gu-IN", "ur": "ur-PK",
}

PUNCT = string.punctuation + " \n\t¿¡。！？，、…“”‘’"

_cache = {}  # only good Google results are stored here


def to_code(value):
    v = (value or "").strip()
    return LANGS.get(v.lower(), v)


def split_punct(text):
    """Return (leading punctuation, core text, trailing punctuation)."""
    no_lead = text.lstrip(PUNCT)
    lead = text[: len(text) - len(no_lead)]
    core = no_lead.rstrip(PUNCT)
    trail = no_lead[len(core):]
    return lead, core, trail


def translate_text(text, source, target):
    key = (text, source, target)
    if key in _cache:
        return _cache[key]

    lead, core, trail = split_punct(text)
    if not core:
        return text

    # 1) Try Google up to 3 times
    for attempt in range(3):
        try:
            result = GoogleTranslator(source=source, target=target).translate(core)
            if result:
                result = lead + result + trail
                _cache[key] = result  # cache only good Google results
                print("USED: Google")
                return result
        except Exception as e:
            print(f"GOOGLE FAILED (try {attempt + 1}):", repr(e))
            time.sleep(1.5)

    # 2) Backup: MyMemory (not cached, since it can be inaccurate)
    result = MyMemoryTranslator(
        source=MYMEMORY.get(source, source),
        target=MYMEMORY.get(target, target),
    ).translate(core)
    if not result:
        raise ValueError("Empty translation result")
    print("USED: MyMemory (backup)")
    return lead + result + trail


@app.route("/", methods=["GET", "POST"])
def home():
    translated_text = ""
    original_text = ""
    source = "English"
    target = "Tamil"
    error = None

    if request.method == "POST":
        original_text = (
            request.form.get("text")
            or request.form.get("original_text")
            or ""
        ).strip()
        source = request.form.get("source") or request.form.get("from_lang") or source
        target = request.form.get("target") or request.form.get("to_lang") or target

        if not original_text:
            error = "Please enter some text to translate."
        elif len(original_text) > MAX_CHARS:
            error = f"Text is too long. Maximum {MAX_CHARS} characters."
        else:
            try:
                translated_text = translate_text(
                    original_text, to_code(source), to_code(target)
                )
            except Exception as e:
                print("TRANSLATION ERROR:", repr(e))
                error = "Translation failed. Please try again later."

    return render_template(
        "index.html",
        translated_text=translated_text,
        original_text=original_text,
        source=source,
        target=target,
        error=error,
    )


if __name__ == "__main__":
    app.run(debug=True)