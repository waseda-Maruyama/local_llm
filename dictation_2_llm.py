import speech_recognition as sr
from faster_whisper import WhisperModel
from openai import OpenAI
from pathlib import Path
import sys

TEMP_WAV_PATH = Path("temp_audio.wav")
PAUSE_SECONDS = 5.0
MAX_RECORD_SECONDS = 30
NOISE_ADJUST_SECONDS = 1.5
ENERGY_FLOOR = 300
ENERGY_SCALE = 1.8

# LM Studioのローカルサーバーに接続
client = OpenAI(base_url="http://127.0.0.1:1234/v1/", api_key="lm-studio")

def load_model():
    print("モデルを準備中...", flush=True)
    model = WhisperModel("turbo", device="cpu", compute_type="int8")
    print("モデル準備完了", flush=True)
    return model

def record_and_chat(model):
    if TEMP_WAV_PATH.exists():
        TEMP_WAV_PATH.unlink()

    recognizer = sr.Recognizer()
    recognizer.pause_threshold = PAUSE_SECONDS
    recognizer.non_speaking_duration = 0.8
    recognizer.phrase_threshold = 0.3
    recognizer.dynamic_energy_threshold = False
    
    with sr.Microphone() as source:
        print("\nマイク初期化中...", flush=True)
        recognizer.adjust_for_ambient_noise(source, duration=NOISE_ADJUST_SECONDS)
        recognizer.energy_threshold = max(ENERGY_FLOOR, recognizer.energy_threshold * ENERGY_SCALE)
        
        print(f"録音中... (話し終わると自動で認識・送信します)", flush=True)
        try:
            audio = recognizer.listen(source, timeout=30, phrase_time_limit=MAX_RECORD_SECONDS)
        except sr.WaitTimeoutError:
            print("音声が入力されませんでした。")
            return

    with TEMP_WAV_PATH.open("wb") as f:
        f.write(audio.get_wav_data())

    # Whisperで文字起こし (ハルシネーション対策済み)
    segments, info = model.transcribe(
        str(TEMP_WAV_PATH), 
        beam_size=5, 
        language="ja",
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
        condition_on_previous_text=False
    )
    
    user_text = "".join([segment.text for segment in segments])
    
    if not user_text.strip():
        print("音声が検出されませんでした。", flush=True)
        return

    print(f"\nあなた: {user_text}")
    print("AI: ", end="", flush=True)

    # LM Studioへ送信（ストリーミング出力）
    try:
        response = client.chat.completions.create(
            model="local-model", # LM Studioで読み込んでいるモデルが自動適用されます
            messages=[
                {"role": "system", "content": "あなたは優秀なエンジニアリング・リサーチアシスタントです。簡潔に、かつ論理的に答えてください。"},
                {"role": "user", "content": user_text}
            ],
            stream=True
        )

        for chunk in response:
            if chunk.choices[0].delta.content:
                print(chunk.choices[0].delta.content, end="", flush=True)
        print("\n")
    except Exception as e:
        print(f"\n[エラー] LM Studioとの通信に失敗しました。サーバーが起動しているか確認してください。詳細: {e}")

if __name__ == "__main__":
    print("起動しました", flush=True)
    model = load_model()
    while True:
        try:
            record_and_chat(model)
        except KeyboardInterrupt:
            print("\n終了します。")
            sys.exit()