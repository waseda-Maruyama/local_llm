import speech_recognition as sr
from faster_whisper import WhisperModel
import pyperclip
from pathlib import Path

TEMP_WAV_PATH = Path("temp_audio.wav")
PAUSE_SECONDS = 5.0
MAX_RECORD_SECONDS = 30
NOISE_ADJUST_SECONDS = 1.5
ENERGY_FLOOR = 300
ENERGY_SCALE = 1.8

def load_model():
    # 初回はここでモデルをダウンロードするため、時間がかかることがあります。
    print("モデルを準備中... (初回は数分かかることがあります)", flush=True)
    model_size = "turbo"  # または "large-v3", 軽さ重視なら "base"
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    print("モデル準備完了", flush=True)
    return model

def record_and_transcribe(model):
    if TEMP_WAV_PATH.exists():
        # 前回実行で残った一時ファイルを先に消して混乱を防ぐ
        TEMP_WAV_PATH.unlink()

    recognizer = sr.Recognizer()
    # 5秒間の無音を検出したら録音を終了する
    recognizer.pause_threshold = PAUSE_SECONDS
    recognizer.non_speaking_duration = 0.8
    recognizer.phrase_threshold = 0.3
    recognizer.dynamic_energy_threshold = False
    with sr.Microphone() as source:
        print("マイク初期化中...", flush=True)
        # 環境音のノイズを学習（Ryzen AIのノイズキャンセルが効いていれば不要な場合も）
        recognizer.adjust_for_ambient_noise(source, duration=NOISE_ADJUST_SECONDS)
        # ノイズ環境で誤検出しにくいよう、学習値をやや厳しめに補正
        recognizer.energy_threshold = max(ENERGY_FLOOR, recognizer.energy_threshold * ENERGY_SCALE)
        print(
            f"録音中... (無音{int(PAUSE_SECONDS)}秒で終了 / 最大{MAX_RECORD_SECONDS}秒)",
            flush=True,
        )
        audio = recognizer.listen(source, timeout=30, phrase_time_limit=MAX_RECORD_SECONDS)

    # 音声データを一時ファイルとして保存
    with TEMP_WAV_PATH.open("wb") as f:
        f.write(audio.get_wav_data())

    print("文字起こし中...", flush=True)
    # Faster Whisperで文字起こし
    segments, info = model.transcribe(
        str(TEMP_WAV_PATH), 
        beam_size=5, 
        language="ja",
        vad_filter=True, # 無音区間をカットしてハルシネーションを防ぐ
        vad_parameters=dict(min_silence_duration_ms=500), # 500msの無音で区切る
        condition_on_previous_text=False # 過去の文脈を無視して独立して認識させる（繰り返しバグ防止）
        )
    
    text = "".join([segment.text for segment in segments])
    print(f"認識結果: {text}", flush=True)

    if not text.strip():
        print("音声が検出されませんでした。", flush=True)
        return

    # 結果をクリップボードにコピー
    pyperclip.copy(text)
    print("クリップボードにコピーしました！", flush=True)


if __name__ == "__main__":
    print("起動しました", flush=True)
    model = load_model()
    record_and_transcribe(model)