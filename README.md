# 簡易じゃんけんアプリ

カメラでユーザーの手（グー・チョキ・パー）を認識して、PCとじゃんけんをするアプリ。

## 使い方

Macの場合は先に portaudio と ffmpeg が必要。

```bash
brew install portaudio ffmpeg
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
python main.py
```

「じゃんけん、ぽん！」の「ぽん」のタイミングで、カメラに手を出してください。
「ぽん」の前に手を出すとフライングで負けになります。
あいこの場合は「あいこでしょ！」で繰り返し、勝ち負けが決まったら終了します。
途中でやめる場合は、カメラ画面を選んで q キーを押してください。

## 仕組み

- 手の認識: MediaPipe Gesture Recognizer
  - Closed_Fist = グー、Victory = チョキ、Open_Palm = パー
  - 誤認識を防ぐため、同じ手が8フレーム続いたら確定します
- PCの手: random で選択
- 音声: pyttsx3（Grandmaの声）でWAVファイルを作成し、pyaudioで再生
  - 音声ファイルは `sounds/` フォルダにあります
  - `make_sounds.py` で作り直せます

## 工夫した点

- 手の認識の確信度と、確定までのゲージを表示します
- あいこの回数を数えて、結果画面に表示します
- 「ぽん」の前に手を出すとフライング判定で負けになります
- モデルファイルがない場合は、初回起動時に自動でダウンロードします
