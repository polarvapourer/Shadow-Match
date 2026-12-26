# Shadow Match

A small student project that checks whether a rewrite of a program behaves
exactly like the original.

The idea comes from Anthropic's article
(Anthropic, 2026)

This is an unofficial student project. It is not made or endorsed by Anthropic.

## What it does

There are two versions of the same tiny chat pipeline:

- `reference/` is written in Python and is treated as correct.
- `candidate/` is a rewrite in Java. It stands in for the article's Rust version.

The pipeline checks a request, fills in defaults, builds the prompt and turns
the model's reply into a response.

`harness/` gives both versions the same request and the same reply, then
compares each step. If they differ, it prints a "fingerprint": the step, the
field, the first byte that differs and both lengths. A fingerprint holds no
request or reply text.

```text
test request --> local model (called once) --> one reply
                                                  |
              request + reply --+--> reference (Python)
                                +--> candidate (Java)
                                          |
                            compare each step --> fingerprints
```

Without `--live`, no model is called. Saved, invented replies are used.

## Requirements

Developed on Windows.

- Python 3.15
- A JDK, version 21 or newer, with `JAVA_HOME` pointing to it
- Maven (the copy inside IntelliJ IDEA also works)
- Ollama, only for live runs

## Setup

Build the Java version from the project folder:

```powershell
mvn -f candidate\pom.xml package
```

For live runs, download the model:

```powershell
ollama pull qwen2.5-coder:3b
```

## Run

```powershell
python -m harness.shadow          # saved replies
python -m harness.shadow --live   # replies from the local model
```

## Test

The tests do not need Ollama.

```powershell
python -m unittest discover -s tests
mvn -f candidate\pom.xml test
```

## Build ShadowMatch.exe

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install pyinstaller==6.22.3
.venv\Scripts\python -m PyInstaller --onefile --name ShadowMatch --icon assets\app.ico --paths . harness\shadow.py
Copy-Item candidate\target\candidate-1.0.0.jar dist\
dist\ShadowMatch.exe
```

The `.exe` needs Java and the `.jar` in the same folder. It needs Ollama only
with `--live`. Run it from a terminal.

## Limitations

- This is a teaching example with a handful of test cases. Matching them does
  not prove the two versions always behave the same.
- The request format is much smaller than a real chat API.
- A request containing a broken character (half of an emoji pair) crashes the
  Python check.
- A damaged reply from Ollama gives a crash instead of a clear message.
- Speed was not measured, so nothing here says one language is faster.

## References

Anthropic (2026). Migrating our messages API to rust. [online] AnthropicAI. Available at: [Migrating our messages API to rust](https://www.anthropic.com/research/migrating-api-to-rust) .

## License

MIT. See [LICENSE](https://github.com/polarvapourer/Shadow-Match/blob/main/LICENSE).
