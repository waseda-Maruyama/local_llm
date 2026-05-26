import speech_recognition as sr
from faster_whisper import WhisperModel
from openai import OpenAI
import requests
import json
import winsound
from pathlib import Path
import sys
import re

# --- 設定値 ---
TEMP_WAV_PATH = Path("temp_audio.wav")
VOICE_WAV_PATH = Path("temp_voice.wav")
PAUSE_SECONDS = 5.0
MAX_RECORD_SECONDS = 30
NOISE_ADJUST_SECONDS = 1.5
ENERGY_FLOOR = 300
ENERGY_SCALE = 1.8

# LM Studioのクライアント
client = OpenAI(base_url="http://127.0.0.1:1234/v1/", api_key="lm-studio")

def load_model():
    print("Whisperモデルを準備中...", flush=True)
    model = WhisperModel("turbo", device="cpu", compute_type="int8")
    print("モデル準備完了", flush=True)
    return model

def play_voicevox(text, speaker_id=89, speed=1.3):
    """
    VOICEVOXで音声を再生する関数（キャラと速度の変更に対応）
    - speaker_id: キャラクターのID（3:ずんだもん, 2:四国めたん, 8:春日部つむぎ 等）
    - speed: 喋る速さ（1.0が標準、1.2で少し早口、1.5でかなり早口）
    """
    if not text.strip():
        return
        
    # 1. 音声合成用のクエリ（設計図）を作成
    query_payload = {"text": text, "speaker": speaker_id}
    query_res = requests.post("http://127.0.0.1:50021/audio_query", params=query_payload)
    
    if query_res.status_code != 200:
        print("VOICEVOXとの通信エラー（audio_query）")
        return

    # ★ここがポイント：取得した設計図（JSON）のパラメーターを書き換える
    query_data = query_res.json()
    query_data["speedScale"] = speed  # ここで話すスピードを変更！
    # query_data["pitchScale"] = 0.0  # (おまけ) 声の高さもここで変えられます

    # 2. 変更した設計図をもとに音声データを合成
    synth_payload = {"speaker": speaker_id}
    synth_res = requests.post(
        "http://127.0.0.1:50021/synthesis", 
        params=synth_payload, 
        data=json.dumps(query_data)
    )

    if synth_res.status_code == 200:
        with VOICE_WAV_PATH.open("wb") as f:
            f.write(synth_res.content)
        # 再生が終わるまで待機
        winsound.PlaySound(str(VOICE_WAV_PATH), winsound.SND_FILENAME)

def record_and_chat(model):
    if TEMP_WAV_PATH.exists():
        TEMP_WAV_PATH.unlink()

    recognizer = sr.Recognizer()
    recognizer.pause_threshold = PAUSE_SECONDS
    recognizer.non_speaking_duration = 0.8
    recognizer.phrase_threshold = 0.3
    recognizer.dynamic_energy_threshold = False
    
    with sr.Microphone() as source:
        print("\n=== マイク待機中 (話しかけてください) ===", flush=True)
        recognizer.adjust_for_ambient_noise(source, duration=NOISE_ADJUST_SECONDS)
        recognizer.energy_threshold = max(ENERGY_FLOOR, recognizer.energy_threshold * ENERGY_SCALE)
        
        try:
            audio = recognizer.listen(source, timeout=30, phrase_time_limit=MAX_RECORD_SECONDS)
        except sr.WaitTimeoutError:
            return

    with TEMP_WAV_PATH.open("wb") as f:
        f.write(audio.get_wav_data())

    # 1. 音声認識 (耳)
    segments, info = model.transcribe(
        str(TEMP_WAV_PATH), beam_size=5, language="ja",
        vad_filter=True, vad_parameters=dict(min_silence_duration_ms=500),
        condition_on_previous_text=False
    )
    user_text = "".join([segment.text for segment in segments])
    
    if not user_text.strip():
        return

    print(f"\nあなた: {user_text}")
    print("AI: ", end="", flush=True)

    # 2. LLM推論 (脳) & 3. 音声合成 (口) のリアルタイム連携
    try:
        response = client.chat.completions.create(
            model="local-model",
            messages=[
                {"role": "system", "content": "あなたは優秀なアシスタントです。会話形式で、相槌を打ちながら短く簡潔に答えてください。"},
                {"role": "user", "content": user_text}
            ],
            stream=True
        )

        buffer = ""
        # 句読点などを区切り文字として判定する正規表現パターン
        split_pattern = re.compile(r'[。！？!\?\n]') 

        for chunk in response:
            content = chunk.choices[0].delta.content
            if content:
                print(content, end="", flush=True)
                buffer += content
                
                # 区切り文字が来たらVOICEVOXへ投げてバッファをクリア
                if split_pattern.search(buffer):
                    play_voicevox(buffer.strip())
                    buffer = ""
        
        # 最後に残った文字列があれば喋らせる
        if buffer.strip():
            play_voicevox(buffer.strip())
            
        print("\n")
    except Exception as e:
        print(f"\n[エラー] {e}")

if __name__ == "__main__":
    print("システムを起動中...", flush=True)
    model = load_model()
    
    # 終了するまで無限ループで対話を続ける
    while True:
        try:
            record_and_chat(model)
        except KeyboardInterrupt:
            print("\n終了します。")
            sys.exit()