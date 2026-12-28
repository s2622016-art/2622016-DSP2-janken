import os

import pyttsx3
from pydub import AudioSegment

SOUNDS = {
    "janken.wav": "じゃんけん、ぽん！",
    "aiko.wav": "あいこでしょ！",
    "win.wav": "あなたの勝ち！",
    "lose.wav": "あなたの負け！",
}


def make_sounds():
    os.makedirs("sounds", exist_ok=True)

    if all(os.path.exists("sounds/" + name) for name in SOUNDS):
        return

    engine = pyttsx3.init()
    voices = engine.getProperty("voices")

    for v in voices:
        if "Grandma" in v.name and "日本語" in v.name:
            engine.setProperty("voice", v.id)
            break

    engine.setProperty("rate", 150)
    engine.setProperty("volume", 0.9)

    for filename, text in SOUNDS.items():
        aiff_path = "sounds/" + filename.replace(".wav", ".aiff")
        wav_path = "sounds/" + filename
        engine.save_to_file(text, aiff_path)
        engine.runAndWait()

        sound = AudioSegment.from_file(aiff_path, format="aiff")
        sound.export(wav_path, format="wav")
        os.remove(aiff_path)
        print(wav_path, "を作成しました")


if __name__ == "__main__":
    make_sounds()
