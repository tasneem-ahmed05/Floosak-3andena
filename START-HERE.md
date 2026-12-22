# Floosak 3andena web edition

This folder contains a separate copy of tasneem-ahmed05/Floosak-3andena at b7376bc. The original README and app.py describe the preserved Streamlit version. Use **server.py** for the new website.

## Windows and VS Code

1. Extract the ZIP to a short folder such as C:\Floosak. Open the folder containing server.py in VS Code.
2. Install 64-bit Python 3.11 or 3.12 from python.org with the Python launcher, and the Microsoft Python extension in VS Code.
3. From Terminal → New Terminal, run these commands in PowerShell. Use -3.11 in the first command if that is your installed version.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r runtime.txt
.\.venv\Scripts\python.exe server.py
~~~

Open http://127.0.0.1:8000 in a browser. Stop with Ctrl+C. To restart, run just the final command. Use Python → Select Interpreter in VS Code and choose .venv. No shell activation, Node, GPU or API key is required. Internet is needed for initial package installation. For a Windows DLL import error, install the Microsoft Visual C++ 2015–2022 x64 Redistributable.

## What runs locally

- Flask and Waitress serve Jinja templates, Inter, CSS and plain JavaScript. The server binds to loopback. No external banking, analytics, chat or translation API is called.
- router.py uses the original joblib classifier and configuration. The deployed model consumes whitespace-normalized English with all-MiniLM-L6-v2, mean pooling and normalized embeddings. It uses the saved strict probability threshold above 0.35 and the saved nine-team lookup. The notebook’s NLTK pipeline belongs to the TF-IDF baseline. Neither model was retrained.
- The default encoder is an FP32 ONNX export of all-MiniLM-L6-v2, bundled from @maycombhq/embed-model 2.0.0-beta.1. See encoder/pins.json, MODEL-CARD.md and LICENSE. The ONNX source revision differs from the original PyTorch packaging. The complete test set matched the saved aggregate scores to six decimal places. Individual floating point values can differ.
- To use SentenceTransformers with the exact revision specified in the original bundle, install the optional dependencies below and restart. This mode needs access to PyTorch and Hugging Face for the initial downloads. It was not tested in this Cloud environment because Hugging Face access was blocked.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r web-requirements.txt
$env:FLOOS_ENCODER = "original"
.\.venv\Scripts\python.exe server.py
~~~

Remove the variable with Remove-Item Env:FLOOS_ENCODER to return to offline mode. Only load trusted joblib files.

## Interaction and limitations

The six service groups and labels come from intent-ui-map.json. Choosing a listed issue directly opens its guidance. Model predictions are separately labeled and signed for the current server process. Old prediction links expire on restart. Guidance in guidance.json is general, case-specific editorial guidance. It has no bank endorsement. Obtain local compliance, privacy and bank policy review before public deployment.

Floos uses bilingual navigation rules and the same /analyze endpoint as Help Center. language.py translates common Egyptian and standard Arabic phrases locally. Unrecognized Arabic requests prompt clarification. It is a limited phrase translator. The chatbot shows the English rendering with Arabic matches. The solution pages are in English. Short follow-ups can use the prior unresolved description. Unrelated or ambiguous text can still be misclassified by a closed-set model.

The app rejects common sensitive patterns, but automated checks cannot detect every secret. Never enter real credentials, identifiers or financial records. Chat uses sessionStorage for the latest 20 entries and pending context in the current tab. Reset clears chat. The help form temporarily holds an unresolved description in sessionStorage for clarification. Close the tab to clear session data. No inquiry database or real banking operations are implemented.

## Verification

From the project folder in another terminal, with the server running for browser tests, run

~~~powershell
.\.venv\Scripts\python.exe tests.py
.\.venv\Scripts\python.exe verify_encoder.py
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe browser_tests.py
~~~

tests.py checks all 77 manual routes and guidance, representative real predictions, invalid input, clarification and signed links. verify_encoder.py computes aggregate metrics on the 3,080 original English test rows without changing the notebook or data. browser_tests.py covers desktop, tablet, mobile, links, forms, chatbot and follow-up flows. Tests were run on Linux with Chromium. Windows setup is documented but was not run here.

The hero, common-issue photos and six objects were extracted from the supplied design package. Floos is a generated adaptation of the supplied robot. Inter is bundled with its license. Check rights for models, datasets and imagery before commercial use.
