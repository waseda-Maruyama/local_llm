# local_llm ローカル音声文字起こしメモ

このフォルダでは、`SpeechRecognition + faster-whisper` を使ったローカル文字起こしを動かします。

## 今回やったこと（要約）

- `uv` で仮想環境を作成
- 最初は Python 3.14 環境だったため、`pyaudio` のビルドで失敗
- Python 3.12 環境に切り替えて再作成
- 依存パッケージを再インストール
- `pyaudio / speech_recognition / faster_whisper / pyperclip` の import 成功を確認

## なぜ 3.12 にしたか

Windows では Python 3.14 だと `pyaudio` がソースビルド扱いになりやすく、
Visual C++ Build Tools が必要になるためです。
Python 3.12 ではホイールが使えてインストールが通りました。

## セットアップ手順（再現用）

PowerShell でこのフォルダを開いた状態で実行:

```powershell
uv python install 3.12
if (Test-Path .venv) { Remove-Item -Recurse -Force .venv }
uv venv --python 3.12 .venv
uv pip install faster-whisper SpeechRecognition pyaudio pyperclip
```

## 動作確認

```powershell
.\.venv\Scripts\python.exe -V
.\.venv\Scripts\python.exe -c "import sys, pyaudio, speech_recognition, faster_whisper, pyperclip; print(sys.version); print('imports OK')"
```

期待される結果:

- Python バージョンが `3.12.x`
- `imports OK` が表示される

## 実行

```powershell
uv run python local_dictation.py
.\.venv\Scripts\python.exe .\local_dictation.py
```

## よくあるハマりどころ

- `uv run local_dicatation.py` はファイル名の綴りミスです（`dictation` が正しい）。
- Windows では `uv run local_dictation.py` だと実行されない場合があるため、`uv run python local_dictation.py` を推奨します。
- 初回起動時は Whisper モデルのダウンロードが走るため、しばらく待ち時間があります。
- 何も起きていないように見える場合は、`local_dictation.py` のログ表示（「起動しました」「モデルを準備中...」）が出るか確認してください。

## 補足

- 初回の文字起こし時はモデルダウンロードで時間がかかることがあります。
- マイク周りで問題が出る場合は、Windows のマイク権限を確認してください。
