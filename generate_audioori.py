import edge_tts
import asyncio
import csv
import os
import subprocess

# --- Settings ---
input_csv = "french_words.csv"
output_mp3 = "lesson_audio_final.mp3"
temp_folder = "temp_audio"

# --- Pause Timings (in seconds) ---
pause_between_alternatives = 1.5   # Pause between "le" and "la" (no "or/ou")
pause_after_french_phrase = 2      # After complete French alternatives
pause_after_english = 2            # After English translation
pause_after_french_2 = 2.5         # After second French repetition
pause_after_french_3 = 2.5         # After third French repetition
pause_between_units = 5            # Between complete units (before new word)

# --- Full path to FFmpeg ---
FFMPEG_PATH = r"C:\ffmpeg\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"

# --- Male voices ---
FRENCH_MALE_VOICE = "fr-FR-HenriNeural"
ENGLISH_MALE_VOICE = "en-US-GuyNeural"

os.makedirs(temp_folder, exist_ok=True)

def generate_silence(duration_sec, filename):
    """Generate properly encoded silent MP3 file"""
    cmd = [
        FFMPEG_PATH, "-y", "-f", "lavfi",
        "-i", f"anullsrc=r=24000:cl=mono",
        "-t", str(duration_sec),
        "-c:a", "libmp3lame",
        "-b:a", "192k",
        "-ar", "24000",
        filename
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

async def generate_audio(text, filename, voice, rate="-15%", volume="+0%"):
    """Generate speech using edge-tts"""
    communicate = edge_tts.Communicate(text, voice, rate=rate, volume=volume)
    await communicate.save(filename)

async def generate_french_alternatives(text, base_filename, voice, segments_list):
    """Generate French alternatives with pauses
    Example: 'le or la' becomes 'le' [1.5s pause] 'la' (no "or/ou" spoken!)
    """
    if ' or ' in text:
        # Split: "le or la" → ["le", "la"]
        parts = [p.strip() for p in text.split(' or ')]
        
        print(f"      📢 Alternatives: {' → '.join(parts)} (with 1.5s pauses)")
        
        for i, part in enumerate(parts):
            # Generate the word
            word_file = f"{base_filename}_part{i}.mp3"
            await generate_audio(part, word_file, voice)
            segments_list.append(word_file)
            
            # Add pause between alternatives (not after last part)
            if i < len(parts) - 1:
                silence_file = f"{base_filename}_pause_{i}.mp3"
                generate_silence(pause_between_alternatives, silence_file)
                segments_list.append(silence_file)
    else:
        # Normal word without alternatives
        await generate_audio(text, base_filename, voice)
        segments_list.append(base_filename)

async def main():
    segments = []
    
    print("🎙️  Generating audio with DISTINCT French alternatives...")
    print(f"⏱️  Timing:")
    print(f"     - Between alternatives (le → la): {pause_between_alternatives} sec")
    print(f"     - After French phrase: {pause_after_french_phrase} sec")
    print(f"     - After English: {pause_after_english} sec")
    print(f"     - After 2nd French: {pause_after_french_2} sec")
    print(f"     - After 3rd French: {pause_after_french_3} sec")
    print(f"     - Between units: {pause_between_units} sec")
    print(f"🗣️  French: {FRENCH_MALE_VOICE}")
    print(f"🗣️  English: {ENGLISH_MALE_VOICE}")
    print(f"📌  Note: 'or' is NOT spoken - only pauses between words\n")
    
    with open(input_csv, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for idx, row in enumerate(reader):
            french = row['French'].strip()
            english = row['English'].strip()
            
            print(f"\n[Word {idx+1}] FR: '{french}' | EN: '{english}'")
            
            # --- FIRST FRENCH (alternatives with pauses, no "or/ou") ---
            base_file = os.path.join(temp_folder, f"segment_{idx}_0")
            await generate_french_alternatives(french, base_file, FRENCH_MALE_VOICE, segments)
            
            # Pause after first French phrase
            silence_1 = os.path.join(temp_folder, f"silence_{idx}_1.mp3")
            generate_silence(pause_after_french_phrase, silence_1)
            segments.append(silence_1)
            
            # --- ENGLISH TRANSLATION ---
            english_file = os.path.join(temp_folder, f"segment_{idx}_english.mp3")
            # Make short English louder and slower
            if len(english) <= 15:
                print(f"      🔊 EN: '{english}' (enhanced)")
                await generate_audio(english, english_file, ENGLISH_MALE_VOICE, rate="-25%", volume="+25%")
            else:
                print(f"      🔊 EN: '{english}'")
                await generate_audio(english, english_file, ENGLISH_MALE_VOICE)
            segments.append(english_file)
            
            # Pause after English
            silence_2 = os.path.join(temp_folder, f"silence_{idx}_2.mp3")
            generate_silence(pause_after_english, silence_2)
            segments.append(silence_2)
            
            # --- SECOND FRENCH ---
            base_file_2 = os.path.join(temp_folder, f"segment_{idx}_2")
            await generate_french_alternatives(french, base_file_2, FRENCH_MALE_VOICE, segments)
            
            # Pause after second French
            silence_3 = os.path.join(temp_folder, f"silence_{idx}_3.mp3")
            generate_silence(pause_after_french_2, silence_3)
            segments.append(silence_3)
            
            # --- THIRD FRENCH ---
            base_file_3 = os.path.join(temp_folder, f"segment_{idx}_3")
            await generate_french_alternatives(french, base_file_3, FRENCH_MALE_VOICE, segments)
            
            # Pause after third French
            silence_4 = os.path.join(temp_folder, f"silence_{idx}_4.mp3")
            generate_silence(pause_after_french_3, silence_4)
            segments.append(silence_4)
            
            # --- UNIT BREAK ---
            silence_unit = os.path.join(temp_folder, f"silence_unit_{idx}.mp3")
            generate_silence(pause_between_units, silence_unit)
            segments.append(silence_unit)
    
    print(f"\n✅ Generated {len(segments)} segments")
    
    # Concatenate
    print("🔗 Combining audio segments...")
    concat_file = os.path.join(temp_folder, "concat_list.txt")
    with open(concat_file, "w", encoding="utf-8") as f:
        for seg in segments:
            abs_path = os.path.abspath(seg).replace('\\', '/')
            f.write(f"file '{abs_path}'\n")
    
    result = subprocess.run([
        FFMPEG_PATH, "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-c:a", "libmp3lame",
        "-b:a", "192k",
        "-ar", "24000",
        output_mp3
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    if result.returncode == 0:
        file_size = os.path.getsize(output_mp3) / (1024 * 1024)
        print(f"\n✅ Audio generated: {output_mp3}")
        print(f"📊 Size: {file_size:.2f} MB")
        print(f"📝 Words: {idx + 1}")
        print(f"\n🎧 What you'll hear for 'le or la':")
        print(f"   'le' [1.5s pause] 'la' [2s] → 'the' [2s]")
        print(f"   'le' [1.5s pause] 'la' [2.5s]")
        print(f"   'le' [1.5s pause] 'la' [2.5s]")
        print(f"   [5s pause] → Next word")
        print(f"\n   No 'or/ou' spoken - just the French words with pauses!")
    else:
        print("\n❌ Error:")
        print(result.stderr)

if __name__ == "__main__":
    asyncio.run(main())

# --- Optional: clean up temporary files ---
# Uncomment to delete temp files:
# import shutil
# shutil.rmtree(temp_folder)