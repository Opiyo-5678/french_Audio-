from gtts import gTTS
import csv
import os
import subprocess

# --- Settings ---
input_csv = "french_words.csv"        # CSV file with 'French' and 'English' columns
output_mp3 = "lesson_audio.mp3"
pause_between_elements = 2            # seconds
pause_between_units = 5               # seconds
temp_folder = "temp_audio"            # temporary files

# --- Full path to FFmpeg ---
FFMPEG_PATH = r"C:\ffmpeg\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"

# --- Ensure temp folder exists ---
os.makedirs(temp_folder, exist_ok=True)

# --- Helper: generate silent mp3 using FFmpeg ---
def generate_silence(duration_sec, filename):
    cmd = [
        FFMPEG_PATH,
        "-y",                      
        "-f", "lavfi",
        "-i", f"anullsrc=r=44100:cl=mono",
        "-t", str(duration_sec),
        filename
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# --- Read CSV and generate audio segments ---
segments = []  # list of mp3 filenames in order

with open(input_csv, newline='', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    for idx, row in enumerate(reader):
        french = row['French']
        english = row['English']

        # Sequence: French → English → French → French
        sequence = [french, english, french, french]

        for i, text in enumerate(sequence):
            lang = 'fr' if i != 1 else 'en'
            filename = os.path.join(temp_folder, f"segment_{idx}_{i}.mp3")
            tts = gTTS(text=text, lang=lang)
            tts.save(filename)
            segments.append(filename)

            # Add pause between elements (except last)
            if i < len(sequence) - 1:
                silence_file = os.path.join(temp_folder, f"silence_elem_{idx}_{i}.mp3")
                generate_silence(pause_between_elements, silence_file)
                segments.append(silence_file)

        # Add longer pause between units
        silence_unit_file = os.path.join(temp_folder, f"silence_unit_{idx}.mp3")
        generate_silence(pause_between_units, silence_unit_file)
        segments.append(silence_unit_file)

# --- Concatenate all segments using FFmpeg ---
concat_file = os.path.join(temp_folder, "concat_list.txt")
with open(concat_file, "w", encoding="utf-8") as f:
    for seg in segments:
        f.write(f"file '{os.path.abspath(seg).replace('\'','\'\\\'\'')}'\n")

subprocess.run([
    FFMPEG_PATH,
    "-y",
    "-f", "concat",
    "-safe", "0",
    "-i", concat_file,
    "-c", "copy",
    output_mp3
], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

print("Audio file generated:", output_mp3)

# --- Optional: clean up temporary files ---
# import shutil
# shutil.rmtree(temp_folder)
