import edge_tts
import asyncio
import csv
import os
import subprocess

# --- Settings ---
input_csv = "french_words.csv"
output_mp3 = "lesson_audio_gender_voices.mp3"
temp_folder = "temp_audio"

# --- Pause Timings (in seconds) - FULLY CUSTOMIZABLE ---
pause_between_alternatives = 0.8   # Pause between "le" and "la" (no "or/ou")
pause_after_french_phrase = 0.8     # After complete French alternatives
pause_after_english = 0.8          # After English translation
pause_after_french_2 = 0.8        # After second French repetition
pause_after_french_3 = 0.8         # After third French repetition
pause_between_units = 1.2            # Between complete units (before new word)

# --- Full path to FFmpeg ---
FFMPEG_PATH = r"C:\ffmpeg\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"

# --- GENDER-SPECIFIC VOICES ---
FRENCH_MALE_VOICE = "fr-FR-HenriNeural"      # Deep, clear male voice for masculine words
FRENCH_FEMALE_VOICE = "fr-FR-DeniseNeural"   # Clear female voice for feminine words
ENGLISH_MALE_VOICE = "en-US-GuyNeural"       # English translation voice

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

async def generate_audio(text, filename, voice, rate="-15%", volume="+0%", is_french=False, gender="m"):
    """Generate speech using edge-tts with gender indication
    French gets extra care for proper pronunciation since it's being learned
    """
    if is_french:
        # CRITICAL: French must be pronounced VERY clearly for learning
        # Slower rate = clearer pronunciation for each syllable
        rate = "-20%"  # Even slower for French learning
        gender_icon = "👨" if gender in ['m', 'n'] else "👩"
        print(f"      🎓 {gender_icon} FR ({gender.upper()}): '{text}'")
    
    communicate = edge_tts.Communicate(text, voice, rate=rate, volume=volume)
    await communicate.save(filename)

def get_voice_for_gender(gender):
    """Select appropriate French voice based on gender
    m (masculine) = male voice
    f (feminine) = female voice
    n (neutral) = male voice (deep, authoritative)
    """
    if gender == 'f':
        return FRENCH_FEMALE_VOICE
    else:  # 'm' or 'n'
        return FRENCH_MALE_VOICE

async def generate_french_alternatives(text, base_filename, segments_list, gender='m'):
    """Generate French alternatives with pauses and GENDER-SPECIFIC voices
    Example: 'le' (male voice) [pause] 'la' (female voice)
    
    Special handling for articles:
    - "le" = masculine → male voice
    - "la" = feminine → female voice
    - "un" = masculine → male voice
    - "une" = feminine → female voice
    """
    if ' or ' in text:
        # Split: "le or la" → ["le", "la"]
        parts = [p.strip() for p in text.split(' or ')]
        
        print(f"      📢 Alternatives: {' → '.join(parts)} (with gender-specific voices + pauses)")
        
        for i, part in enumerate(parts):
            # Determine gender for each alternative
            # Special logic: "le" and "un" are masculine, "la" and "une" are feminine
            if part in ['le', 'un']:
                part_gender = 'm'
            elif part in ['la', 'une']:
                part_gender = 'f'
            else:
                part_gender = gender  # Use the word's gender
            
            # Select voice based on gender
            voice = get_voice_for_gender(part_gender)
            
            # Generate the word with French learning mode
            word_file = f"{base_filename}_part{i}.mp3"
            await generate_audio(part, word_file, voice, is_french=True, gender=part_gender)
            segments_list.append(word_file)
            
            # Add pause between alternatives (not after last part)
            if i < len(parts) - 1:
                silence_file = f"{base_filename}_pause_{i}.mp3"
                generate_silence(pause_between_alternatives, silence_file)
                segments_list.append(silence_file)
    else:
        # Normal word without alternatives - use gender-appropriate voice
        voice = get_voice_for_gender(gender)
        await generate_audio(text, base_filename, voice, is_french=True, gender=gender)
        segments_list.append(base_filename)

async def main():
    segments = []
    
    print("🎙️  GENDER-AWARE French Learning Audio Generator")
    print("=" * 60)
    print(f"⏱️  Pause Timings:")
    print(f"     - Between alternatives (le → la): {pause_between_alternatives} sec")
    print(f"     - After French phrase: {pause_after_french_phrase} sec")
    print(f"     - After English: {pause_after_english} sec")
    print(f"     - After 2nd French: {pause_after_french_2} sec")
    print(f"     - After 3rd French: {pause_after_french_3} sec")
    print(f"     - Between units: {pause_between_units} sec")
    print(f"\n🗣️  Voices:")
    print(f"     👨 Masculine/Neutral: {FRENCH_MALE_VOICE} (20% slower, clear)")
    print(f"     👩 Feminine: {FRENCH_FEMALE_VOICE} (20% slower, clear)")
    print(f"     🇺🇸 English: {ENGLISH_MALE_VOICE}")
    print(f"\n📌  Pattern: FR → EN → FR → FR (3 repetitions)")
    print(f"📌  'or' is NOT spoken - only pauses between words")
    print("=" * 60 + "\n")
    
    with open(input_csv, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        word_count = 0
        
        for idx, row in enumerate(reader):
            french = row['French'].strip()
            english = row['English'].strip()
            gender = row['Gender'].strip().lower()  # 'm', 'f', or 'n'
            
            word_count += 1
            gender_symbol = "👨" if gender in ['m', 'n'] else "👩"
            
            print(f"\n[Word {word_count}] {gender_symbol} FR: '{french}' ({gender.upper()}) | EN: '{english}'")
            
            # --- FIRST FRENCH (alternatives with pauses, gender-specific voices) ---
            base_file = os.path.join(temp_folder, f"segment_{idx}_0")
            await generate_french_alternatives(french, base_file, segments, gender)
            
            # Pause after first French phrase
            silence_1 = os.path.join(temp_folder, f"silence_{idx}_1.mp3")
            generate_silence(pause_after_french_phrase, silence_1)
            segments.append(silence_1)
            
            # --- ENGLISH TRANSLATION ---
            english_file = os.path.join(temp_folder, f"segment_{idx}_english.mp3")
            # Make short English louder and slower
            if len(english) <= 15:
                print(f"      🔊 EN: '{english}' (enhanced)")
                await generate_audio(english, english_file, ENGLISH_MALE_VOICE, rate="-25%", volume="+25%", is_french=False)
            else:
                print(f"      🔊 EN: '{english}'")
                await generate_audio(english, english_file, ENGLISH_MALE_VOICE, rate="-15%", volume="+0%", is_french=False)
            segments.append(english_file)
            
            # Pause after English
            silence_2 = os.path.join(temp_folder, f"silence_{idx}_2.mp3")
            generate_silence(pause_after_english, silence_2)
            segments.append(silence_2)
            
            # --- SECOND FRENCH (repetition for reinforcement) ---
            base_file_2 = os.path.join(temp_folder, f"segment_{idx}_2")
            await generate_french_alternatives(french, base_file_2, segments, gender)
            
            # Pause after second French
            silence_3 = os.path.join(temp_folder, f"silence_{idx}_3.mp3")
            generate_silence(pause_after_french_2, silence_3)
            segments.append(silence_3)
            
            # --- THIRD FRENCH (final repetition) ---
            base_file_3 = os.path.join(temp_folder, f"segment_{idx}_3")
            await generate_french_alternatives(french, base_file_3, segments, gender)
            
            # Pause after third French
            silence_4 = os.path.join(temp_folder, f"silence_{idx}_4.mp3")
            generate_silence(pause_after_french_3, silence_4)
            segments.append(silence_4)
            
            # --- UNIT BREAK ---
            silence_unit = os.path.join(temp_folder, f"silence_unit_{idx}.mp3")
            generate_silence(pause_between_units, silence_unit)
            segments.append(silence_unit)
    
    print(f"\n✅ Generated {len(segments)} audio segments")
    
    # Concatenate all segments into final MP3
    print("\n🔗 Combining audio segments into final lesson...")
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
        print(f"\n" + "=" * 60)
        print(f"✅ SUCCESS! Audio lesson generated:")
        print(f"📁 File: {output_mp3}")
        print(f"📊 Size: {file_size:.2f} MB")
        print(f"📝 Words: {word_count}")
        print(f"\n🎧 Example playback for 'le or la':")
        print(f"   👨 'le' [0.9s pause] 👩 'la' [0.9s]")
        print(f"   → 🇺🇸 'the' [0.9s]")
        print(f"   👨 'le' [0.9s pause] 👩 'la' [0.9s]")
        print(f"   👨 'le' [0.9s pause] 👩 'la' [0.9s]")
        print(f"   [1.5s pause] → Next word")
        print(f"\n🎓 Learning Features:")
        print(f"   ✓ Male voice for masculine words (le, homme, livre)")
        print(f"   ✓ Female voice for feminine words (la, femme, maison)")
        print(f"   ✓ Male voice for neutral words (et, mais, très)")
        print(f"   ✓ 20% slower French for clear pronunciation")
        print(f"   ✓ 3 repetitions for memory reinforcement")
        print(f"   ✓ Natural pauses between alternatives")
        print("=" * 60)
    else:
        print("\n❌ Error during audio generation:")
        print(result.stderr)

if __name__ == "__main__":
    asyncio.run(main())