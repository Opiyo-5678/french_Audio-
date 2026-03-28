import edge_tts
import asyncio
import csv
import os
import subprocess

# --- Settings ---
input_csv = "french_words.csv"
output_mp3 = "lesson_audio.mp3"
temp_folder = "temp_audio"

# --- Pause Timings (in seconds) - CORRECTED: 2-2-2.5-2.5-5 ---
pause_after_french_1 = 2        # After first French word
pause_after_english = 2         # After English translation
pause_after_french_2 = 2.5      # After second French word
pause_after_french_3 = 2.5      # After third French word
pause_between_units = 5         # Between complete units (before new word)

# --- Full path to FFmpeg ---
FFMPEG_PATH = r"C:\ffmpeg\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"

# --- Male voices (Deep, clear, professional) ---
FRENCH_MALE_VOICE = "fr-FR-HenriNeural"  # Deep French male voice
ENGLISH_MALE_VOICE = "en-US-GuyNeural"   # Deep English male voice

os.makedirs(temp_folder, exist_ok=True)

def generate_silence(duration_sec, filename):
    """Generate properly encoded silent MP3 file"""
    cmd = [
        FFMPEG_PATH, "-y", "-f", "lavfi",
        "-i", f"anullsrc=r=44100:cl=mono",
        "-t", str(duration_sec),
        "-c:a", "libmp3lame",  # Encode as MP3 (NOT raw)
        "-b:a", "192k",
        filename
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

async def generate_audio(text, filename, voice):
    """Generate speech using edge-tts with slightly slower rate for clarity"""
    communicate = edge_tts.Communicate(text, voice, rate="-10%")
    await communicate.save(filename)

def process_text(text):
    """Replace slash notation with 'or' for natural speech
    Examples:
    - "le / la" becomes "le or la"
    - "un / une" becomes "un or une"
    """
    return text.replace(' / ', ' or ')

async def main():
    segments = []
    pause_timings = [
        pause_after_french_1,
        pause_after_english,
        pause_after_french_2,
        pause_after_french_3
    ]
    
    print("🎙️  Generating audio segments...")
    print(f"⏱️  Timing: {pause_after_french_1}-{pause_after_english}-{pause_after_french_2}-{pause_after_french_3}-{pause_between_units} seconds")
    print(f"🗣️  Voices: {FRENCH_MALE_VOICE} (French), {ENGLISH_MALE_VOICE} (English)\n")
    
    with open(input_csv, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for idx, row in enumerate(reader):
            french_raw = row['French'].strip()
            english_raw = row['English'].strip()
            
            # Process slash notation: "le / la" → "le or la"
            french = process_text(french_raw)
            english = process_text(english_raw)
            
            print(f"[{idx+1}] Processing: {french_raw} = {english_raw}")
            
            # Sequence: French → English → French → French
            sequence = [
                (french, FRENCH_MALE_VOICE),
                (english, ENGLISH_MALE_VOICE),
                (french, FRENCH_MALE_VOICE),
                (french, FRENCH_MALE_VOICE)
            ]
            
            for i, (text, voice) in enumerate(sequence):
                # Generate speech
                filename = os.path.join(temp_folder, f"segment_{idx}_{i}.mp3")
                await generate_audio(text, filename, voice)
                segments.append(filename)
                
                # Add pause after this element
                pause_duration = pause_timings[i]
                silence_file = os.path.join(temp_folder, f"silence_elem_{idx}_{i}.mp3")
                generate_silence(pause_duration, silence_file)
                segments.append(silence_file)
            
            # Add longer pause between units (before next word)
            silence_unit_file = os.path.join(temp_folder, f"silence_unit_{idx}.mp3")
            generate_silence(pause_between_units, silence_unit_file)
            segments.append(silence_unit_file)
    
    print(f"\n✅ Generated {len(segments)} audio segments")
    
    # --- Concatenate all segments using FFmpeg ---
    print("🔗 Combining audio segments...")
    concat_file = os.path.join(temp_folder, "concat_list.txt")
    with open(concat_file, "w", encoding="utf-8") as f:
        for seg in segments:
            # Properly escape paths for FFmpeg
            abs_path = os.path.abspath(seg).replace('\\', '/')
            f.write(f"file '{abs_path}'\n")
    
    # CRITICAL FIX: Use -c:a libmp3lame instead of -c copy
    # This re-encodes all segments for compatibility
    result = subprocess.run([
        FFMPEG_PATH, "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-c:a", "libmp3lame",  # Re-encode (not copy) to ensure pauses work
        "-b:a", "192k",
        output_mp3
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    if result.returncode == 0:
        file_size = os.path.getsize(output_mp3) / (1024 * 1024)
        print(f"\n✅ Audio file generated successfully: {output_mp3}")
        print(f"📊 File size: {file_size:.2f} MB")
        print(f"📝 Total words: {idx + 1}")
        print(f"\n🎧 Ready for learning!")
    else:
        print("\n❌ Error during concatenation:")
        print(result.stderr)

if __name__ == "__main__":
    asyncio.run(main())

# --- Optional: clean up temporary files ---
# Uncomment to delete temp files after generation:
# import shutil
# shutil.rmtree(temp_folder)
# print("🧹 Temporary files cleaned")