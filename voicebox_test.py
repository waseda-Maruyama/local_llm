import requests
import json
import winsound
from pathlib import Path

VOICE_WAV_PATH = Path("temp_voice.wav")

def play_voicevox(text, speaker_id=3):
    """
    VOICEVOXのAPIを叩いて音声を生成し、再生する関数
    speaker_id: 3 は「ずんだもん（ノーマル）」、2 は「四国めたん（ノーマル）」など
    """
    print("音声を生成中...", flush=True)
    
    # 1. テキストから音声合成用のクエリ（設計図）を作成
    query_payload = {"text": text, "speaker": speaker_id}
    query_res = requests.post("http://127.0.0.1:50021/audio_query", params=query_payload)
    
    if query_res.status_code != 200:
        print("VOICEVOXとの通信エラー（audio_query）")
        return

    # 2. クエリをもとに実際の音声データ（WAV）を合成
    synth_payload = {"speaker": speaker_id}
    synth_res = requests.post(
        "http://127.0.0.1:50021/synthesis", 
        params=synth_payload, 
        data=json.dumps(query_res.json())
    )

    if synth_res.status_code != 200:
        print("VOICEVOXとの通信エラー（synthesis）")
        return

    # 3. 音声データを一時ファイルに保存して再生
    with VOICE_WAV_PATH.open("wb") as f:
        f.write(synth_res.content)
    
    # Windowsの標準機能でWAVファイルを再生
    winsound.PlaySound(str(VOICE_WAV_PATH), winsound.SND_FILENAME)

play_voicevox("こんにちは、これはテストです。")