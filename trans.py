
import pandas as pd
import yt_dlp
import whisper
import os
import time
from google import genai
from google.genai import types

# --- CONFIGURATION ---
API_KEY = "-----------------------------------------"  # 👈 Replace with your Gemini API key
client = genai.Client(api_key=API_KEY)
whisper_model = whisper.load_model("base") 
# MODEL_NAME = "gemini-2.5-flash"
# MODEL_NAME = "gemini-2.5-flash-lite"
MODEL_NAME = "gemini-3-flash-preview"

def download_audio(url, audio_id):
    print(f"📥 Downloading audio for {audio_id}...")
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f"{audio_id}.%(ext)s",
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'm4a', 
            'preferredquality': '192',
        }],
        'quiet': True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return f"{audio_id}.m4a" # 👈 Corrected extension

def safe_gemini_call(raw_text, audio_path, audio_id):
    """Uploads the local file using the correct 'file' keyword."""
    prompt = (
        "I have a verbatim transcript from Whisper. Use the audio context to label speakers "
        "and clean up formatting. DO NOT SUMMARIZE. Keep it verbatim.\n\n"
        f"TEXT:\n{raw_text}"
    )
    
    # 1. Upload using the correct keyword: file=
    print(f"☁️ Uploading {audio_id} to Gemini...")
    uploaded_file = client.files.upload(file=audio_path)
    
    # 2. Wait for the file to move from PROCESSING to ACTIVE
    print(f"⏳ Waiting for Gemini to process audio...")
    while uploaded_file.state.name == "PROCESSING":
        time.sleep(3)
        uploaded_file = client.files.get(name=uploaded_file.name)
    
    if uploaded_file.state.name == "FAILED":
        raise ValueError(f"Gemini file processing failed for {audio_id}")

    # 3. Call the model
    for attempt in range(3):
        try:
            print(f"🧠 Gemini labeling {audio_id} (Attempt {attempt + 1})...")
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=[uploaded_file, prompt]
            )
            return response.text
        except Exception as e:
            if "429" in str(e):
                print("🛑 Rate limit hit. Sleeping 60s...")
                time.sleep(60)
            else:
                print(f"⚠️ Attempt {attempt+1} failed: {e}")
                time.sleep(10)
    return None

def main():
    df = pd.read_excel("Video.xlsx")
    if not os.path.exists("transcripts"): os.makedirs("transcripts")

    for _, row in df.iterrows():
        audio_id, url = str(row['File No.']), str(row['URL']).strip()
        output_file = f"transcripts/{audio_id}.txt"
        if os.path.exists(output_file): continue

        try:
            audio_file = download_audio(url, audio_id)
            print(f"🎙️ Whisper transcribing {audio_id}...")
            raw_text = whisper_model.transcribe(audio_file)['text']
            
            # Pass the actual file path now
            final_transcript = safe_gemini_call(raw_text, audio_file, audio_id)
            
            if final_transcript:
                with open(output_file, "w", encoding="utf-8") as f:
                    f.write(final_transcript)
                print(f"✅ Saved {audio_id}")
            
            if os.path.exists(audio_file): os.remove(audio_file)
            
        except Exception as e:
            print(f"❌ Failed {audio_id}: {e}")

if __name__ == "__main__":
    main()