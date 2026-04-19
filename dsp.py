import os
import numpy as np
import soundfile as sf


def process_audio(input_path: str, output_path: str, make_mono: bool, target_db: float = -9.0):

    # If input is MP3, convert to WAV first using pydub + ffmpeg
    if input_path.lower().endswith(".mp3"):
        from pydub import AudioSegment
        temp_wav = input_path.replace(".mp3", "_converted.wav")
        AudioSegment.from_mp3(input_path).export(temp_wav, format="wav")
        os.remove(input_path)
        input_path = temp_wav

    # Read the audio file from disk
    audio, sample_rate = sf.read(input_path)

    # Stereo to mono - average left and right channels
    if make_mono and audio.ndim == 2:
        audio = np.mean(audio, axis=1)

    # Find the current peak level in dB
    current_peak_db = 20.0 * np.log10(np.max(np.abs(audio)))

    # Calculate how much gain we need to reach target_db
    gain_db = target_db - current_peak_db
    gain_linear = 10 ** (gain_db / 20.0)

    # Apply gain
    audio = audio * gain_linear

    # Verify result
    result_peak_db = 20.0 * np.log10(np.max(np.abs(audio)))
    print(f"Peak before: {current_peak_db:.2f} dB")
    print(f"Peak after:  {result_peak_db:.2f} dB")

    # Write processed audio to disk
    sf.write(output_path, audio, sample_rate)
    print(f"Processed: {output_path}")