import edge_tts
import asyncio
import csv
import os
import subprocess

# --- Settings ---
input_csv = "french_words.csv"
output_mp3 = "lesson_audio.mp3"
pause_french_to_english = 3
pause_before_french_reps = 4
pause_between_french_reps = 3
pause_between_units = 6
temp_folder = "temp_audio"

# --- Full path to FFmpeg ---
FFMPEG_PATH = r"C:\ffmpeg\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"

# --- Male voices ---
FRENCH_MALE_VOICE = "fr-FR-HenriNeural"  # Deep French male voice
ENGLISH_MALE_VOICE = "en-US-GuyNeural"   # Deep English male voice

os.makedirs(temp_folder, exist_ok=True)

def generate_silence(duration_sec, filename):
    cmd = [
        FFMPEG_PATH, "-y", "-f", "lavfi",
        "-i", f"anullsrc=r=44100:cl=mono",
        "-t", str(duration_sec),
        "-c:a", "libmp3lame", "-b:a", "192k",
        filename
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

async def generate_audio(text, filename, voice):
    communicate = edge_tts.Communicate(text, voice, rate="-10%")  # Slightly slower for clarity
    await communicate.save(filename)

async def main():
    segments = []
    
    print("Generating audio segments...")
    with open(input_csv, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for idx, row in enumerate(reader):
            french = row['French']
            english = row['English']
            
            print(f"Processing: {french} - {english}")
            
            sequence = [
                (french, FRENCH_MALE_VOICE),
                (english, ENGLISH_MALE_VOICE),
                (french, FRENCH_MALE_VOICE),
                (french, FRENCH_MALE_VOICE)
            ]
            
            for i, (text, voice) in enumerate(sequence):
                filename = os.path.join(temp_folder, f"segment_{idx}_{i}.mp3")
                await generate_audio(text, filename, voice)
                segments.append(filename)
                
                if i == 0:
                    silence_file = os.path.join(temp_folder, f"silence_elem_{idx}_{i}.mp3")
                    generate_silence(pause_french_to_english, silence_file)
                    segments.append(silence_file)
                elif i == 1:
                    silence_file = os.path.join(temp_folder, f"silence_elem_{idx}_{i}.mp3")
                    generate_silence(pause_before_french_reps, silence_file)
                    segments.append(silence_file)
                elif i == 2:
                    silence_file = os.path.join(temp_folder, f"silence_elem_{idx}_{i}.mp3")
                    generate_silence(pause_between_french_reps, silence_file)
                    segments.append(silence_file)
            
            silence_unit_file = os.path.join(temp_folder, f"silence_unit_{idx}.mp3")
            generate_silence(pause_between_units, silence_unit_file)
            segments.append(silence_unit_file)
    
    print("\nCombining audio segments...")
    concat_file = os.path.join(temp_folder, "concat_list.txt")
    with open(concat_file, "w", encoding="utf-8") as f:
        for seg in segments:
            f.write(f"file '{os.path.abspath(seg).replace('\'','\'\\\'\'')}'\n")
    
    subprocess.run([
        FFMPEG_PATH, "-y", "-f", "concat", "-safe", "0",
        "-i", concat_file, "-c", "copy", output_mp3
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    print(f"\n✓ Audio file generated: {output_mp3}")

if __name__ == "__main__":
    asyncio.run(main())