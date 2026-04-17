import whisper
import librosa
import numpy as np
from typing import Dict, Any, List
import asyncio
import concurrent.futures
import subprocess
import tempfile
import os
import traceback


class AudioAnalysisAgent:
    def __init__(self):
        print("🔊 Loading Whisper base model...")
        self.model = whisper.load_model("base")
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

    async def analyze(self, audio_path: str) -> Dict[str, Any]:
        try:
            print("🎤 Starting audio analysis...")
            loop = asyncio.get_event_loop()
            result = await asyncio.wait_for(
                loop.run_in_executor(self._executor, self._analyze_sync, audio_path),
                timeout=300
            )
            return result
        except asyncio.TimeoutError:
            print("⚠️ Audio analysis timed out — using fallback")
            return self._get_fallback_analysis()
        except Exception as e:
            print(f"❌ Audio analysis failed: {e}")
            traceback.print_exc()
            return self._get_fallback_analysis()

    def _extract_audio_from_video(self, video_path: str) -> str:
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp.close()
        wav_path = tmp.name
        cmd = [
            "ffmpeg", "-y", "-i", video_path,
            "-vn", "-acodec", "pcm_s16le",
            "-ar", "16000", "-ac", "1", wav_path
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=120)
        if result.returncode != 0:
            os.unlink(wav_path)
            raise RuntimeError(f"ffmpeg failed:\n{result.stderr.decode()}")
        return wav_path

    def _analyze_sync(self, media_path: str) -> Dict[str, Any]:
        ext = os.path.splitext(media_path)[1].lower()
        video_extensions = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv", ".wmv"}
        tmp_wav = None

        if ext in video_extensions:
            print(f"🎬 Detected video file ({ext}), extracting audio with ffmpeg...")
            tmp_wav = self._extract_audio_from_video(media_path)
            audio_path = tmp_wav
        else:
            audio_path = media_path

        try:
            y, sr = librosa.load(audio_path, sr=16000, mono=True)
            duration = librosa.get_duration(y=y, sr=sr)
            print(f"🎵 Audio loaded: {duration:.1f}s")

            MAX_SECONDS = 300
            if duration > MAX_SECONDS:
                y_analysis = y[:MAX_SECONDS * sr]
                analysis_duration = MAX_SECONDS
            else:
                y_analysis = y
                analysis_duration = duration

            # ── FIX: Normalize audio amplitude ──────────────────────────────
            # MP4-extracted audio often has very low RMS due to codec compression.
            # Normalizing ensures volume/consistency scores reflect actual speech
            # dynamics rather than penalizing the source format.
            peak = np.max(np.abs(y_analysis))
            if peak > 0:
                y_normalized = y_analysis / peak * 0.8
            else:
                y_normalized = y_analysis

            print("📝 Transcribing with Whisper (base)...")
            whisper_result = self.model.transcribe(
                audio_path,
                language="en",
                fp16=False,
                condition_on_previous_text=True,
                task="transcribe",
                verbose=False,
            )
            transcript = whisper_result["text"].strip()
            word_count = len(transcript.split())
            print(f"✅ Transcribed {word_count} words")

            rms                = librosa.feature.rms(y=y_normalized)[0]
            spectral_centroids = librosa.feature.spectral_centroid(y=y_normalized, sr=sr)[0]
            zcr                = librosa.feature.zero_crossing_rate(y=y_normalized)[0]

            volume_score      = self._volume_score(rms)
            clarity_score     = self._clarity_score(spectral_centroids, zcr)
            pace_score        = self._pace_score(word_count, analysis_duration)
            tone_score        = self._tone_score(spectral_centroids)
            consistency_score = self._consistency_score(rms)

            overall = round(
                volume_score * 0.20 + clarity_score * 0.25 +
                pace_score   * 0.25 + tone_score    * 0.15 +
                consistency_score * 0.15,
                1
            )

            speech = self._speech_patterns(transcript, rms)
            wpm    = int((word_count / analysis_duration) * 60) if analysis_duration else 0

            print(f"📊 Audio scores — volume:{volume_score} clarity:{clarity_score} "
                  f"pace:{pace_score} tone:{tone_score} consistency:{consistency_score} → overall:{overall}")

            return {
                "score":       overall,
                "transcript":  transcript,
                "feedback":    self._feedback(overall, speech, wpm, word_count, analysis_duration),
                "recommendations": self._recommendations(overall, speech, np.mean(rms)),
                "detailed_metrics": {
                    "volume_score":        volume_score,
                    "clarity_score":       clarity_score,
                    "pace_score":          pace_score,
                    "tone_score":          tone_score,
                    "consistency_score":   consistency_score,
                    "words_per_minute":    wpm,
                    "filler_word_count":   speech["filler_words"]["count"],
                    "pause_effectiveness": speech["pause_analysis"]["score"],
                    "audio_duration":      analysis_duration,
                    "word_count":          word_count,
                },
            }

        finally:
            if tmp_wav and os.path.exists(tmp_wav):
                os.unlink(tmp_wav)

    # ── FIXED SCORING THRESHOLDS ─────────────────────────────────────────────

    def _volume_score(self, rms):
        """Calibrated for normalized audio (peak ~0.8). Good speech RMS = 0.05–0.25."""
        avg = float(np.mean(rms))
        if 0.05 <= avg <= 0.25:  return 9.0
        if 0.03 <= avg < 0.05:   return 7.0
        if 0.25 < avg <= 0.40:   return 7.0
        if 0.01 <= avg < 0.03:   return 5.0
        if avg > 0.40:            return 5.0
        return 3.0

    def _clarity_score(self, sc, zcr):
        """Speech centroid typically 1500–3500 Hz. Mapped to realistic score range."""
        avg_sc  = float(np.mean(sc))
        avg_zcr = float(np.mean(zcr))
        base = float(np.interp(avg_sc, [500, 1500, 3000, 5000], [2.0, 5.0, 7.0, 6.0]))
        if avg_zcr > 0.15:   base -= 1.5
        elif avg_zcr < 0.03: base += 0.5
        return max(min(base + 2.0, 10.0), 1.0)

    def _pace_score(self, wc, dur):
        if not dur: return 5.0
        wpm = (wc / dur) * 60
        if   140 <= wpm <= 160: return 9.0
        elif 130 <= wpm <= 170: return 8.0
        elif 120 <= wpm <= 180: return 7.0
        elif 110 <= wpm <= 190: return 6.0
        elif 100 <= wpm <= 200: return 5.0
        elif wpm < 100:         return 4.0
        return 3.0

    def _tone_score(self, sc):
        """
        FIX: Old thresholds (500k, 200k Hz²) were impossibly high for speech.
        Real speech spectral variance = 5k–100k Hz². Rescaled accordingly.
        """
        var = float(np.var(sc))
        if var > 80000:  return 9.0
        if var > 40000:  return 8.0
        if var > 15000:  return 6.0
        if var > 5000:   return 4.0
        return 2.0

    def _consistency_score(self, rms):
        """
        FIX: Old thresholds (0.00005 etc) were for raw mic recordings.
        After normalization, variance is in 0.001–0.05 range for good speech.
        """
        var = float(np.var(rms))
        if var < 0.002:   return 9.0
        if var < 0.005:   return 7.0
        if var < 0.015:   return 5.0
        if var < 0.030:   return 3.0
        return 1.0

    def _speech_patterns(self, transcript: str, rms: np.ndarray) -> Dict:
        fillers      = {"um", "uh", "like", "you know", "so", "actually", "basically", "literally"}
        words        = transcript.lower().split()
        found        = [w for w in words if w in fillers]
        filler_ratio = len(found) / max(len(words), 1)

        silence_threshold = float(np.mean(rms)) * 0.15
        silent      = int(np.sum(rms < silence_threshold))
        pause_ratio = silent / max(len(rms), 1)

        filler_score = (9.0 if filler_ratio < 0.01 else
                        7.0 if filler_ratio < 0.02 else
                        5.0 if filler_ratio < 0.04 else 3.0)
        pause_score  = (8.0 if 0.1 <= pause_ratio <= 0.25 else
                        6.0 if 0.05 <= pause_ratio <= 0.3 else 4.0)

        return {
            "filler_words":   {"count": len(found), "words": found, "ratio": filler_ratio, "score": filler_score},
            "pause_analysis": {"pause_ratio": pause_ratio, "score": pause_score},
        }

    def _feedback(self, score, sp, wpm, wc, dur):
        fc = sp["filler_words"]["count"]
        if score >= 8.0:
            return f"Excellent vocal delivery. Pace {wpm} WPM is ideal; {fc} filler words detected."
        if score >= 6.0:
            issues = []
            if wpm < 130: issues.append("pace slightly slow")
            elif wpm > 170: issues.append("pace slightly fast")
            if fc > 3: issues.append(f"{fc} filler words")
            return ("Solid delivery. " +
                    ("; ".join(issues) + " — refine these for a polished result." if issues
                     else "Minor refinements recommended."))
        if score >= 4.0:
            return f"Delivery needs work. Pace: {wpm} WPM, filler words: {fc}. Focus on pace control and reducing fillers."
        return "Fundamental vocal skills require development. Prioritise pace, clarity, and reducing filler words."

    def _recommendations(self, score, sp, avg_rms):
        recs = []
        fc = sp["filler_words"]["count"]
        if fc > 5:
            recs.append("Record yourself and count filler words — pause silently instead of saying 'um' or 'uh'.")
        if score < 7.0:
            recs.append("Use a metronome app at 140–160 BPM to develop natural speech rhythm.")
        if sp["pause_analysis"]["score"] < 6.0:
            recs.append("Insert deliberate 2-second pauses before key points for emphasis.")
        if score < 5.0:
            recs.append("Read aloud for 10 minutes daily to build vocal stamina and consistency.")
        return recs[:3]

    def _get_fallback_analysis(self):
        return {
            "score": 5.0,
            "transcript": "",
            "feedback": "Audio analysis could not be completed. Ensure ffmpeg is installed and the video is valid.",
            "recommendations": [
                "Install ffmpeg: https://ffmpeg.org/download.html",
                "Ensure the video file has a valid audio track.",
                "Speak clearly with minimal background noise.",
            ],
        }









# import whisper
# import librosa
# import numpy as np
# from typing import Dict, Any, List
# import asyncio
# import concurrent.futures
# import subprocess
# import tempfile
# import os
# import traceback


# class AudioAnalysisAgent:
#     def __init__(self):
#         # Use "base" model — much better accuracy than "tiny", still fast enough
#         # For best accuracy on speeches, "small" or "medium" is recommended
#         print("🔊 Loading Whisper base model...")
#         self.model = whisper.load_model("base")
#         self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

#     async def analyze(self, audio_path: str) -> Dict[str, Any]:
#         try:
#             print("🎤 Starting audio analysis...")
#             loop = asyncio.get_event_loop()
#             result = await asyncio.wait_for(
#                 loop.run_in_executor(self._executor, self._analyze_sync, audio_path),
#                 timeout=300  # 5-min hard cap (base model is slower than tiny)
#             )
#             return result
#         except asyncio.TimeoutError:
#             print("⚠️ Audio analysis timed out — using fallback")
#             return self._get_fallback_analysis()
#         except Exception as e:
#             print(f"❌ Audio analysis failed: {e}")
#             traceback.print_exc()
#             return self._get_fallback_analysis()

#     def _extract_audio_from_video(self, video_path: str) -> str:
#         """
#         Extract audio track from MP4/MOV/AVI into a temporary WAV file.
#         Returns path to the WAV file (caller must delete it).
#         Requires ffmpeg to be installed.
#         """
#         tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
#         tmp.close()
#         wav_path = tmp.name

#         cmd = [
#             "ffmpeg", "-y",
#             "-i", video_path,
#             "-vn",                    # no video
#             "-acodec", "pcm_s16le",   # 16-bit PCM
#             "-ar", "16000",           # 16 kHz (Whisper native)
#             "-ac", "1",               # mono
#             wav_path
#         ]
#         result = subprocess.run(cmd, capture_output=True, timeout=120)
#         if result.returncode != 0:
#             os.unlink(wav_path)
#             raise RuntimeError(
#                 f"ffmpeg audio extraction failed:\n{result.stderr.decode()}"
#             )
#         return wav_path

#     def _analyze_sync(self, media_path: str) -> Dict[str, Any]:
#         """All heavy work here — runs in thread pool."""

#         # ── Step 1: Extract audio if input is a video file ──────────────────
#         ext = os.path.splitext(media_path)[1].lower()
#         video_extensions = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv", ".wmv"}
#         tmp_wav = None

#         if ext in video_extensions:
#             print(f"🎬 Detected video file ({ext}), extracting audio with ffmpeg...")
#             tmp_wav = self._extract_audio_from_video(media_path)
#             audio_path = tmp_wav
#         else:
#             audio_path = media_path

#         try:
#             # ── Step 2: Load audio via librosa ───────────────────────────────
#             y, sr = librosa.load(audio_path, sr=16000, mono=True)
#             duration = librosa.get_duration(y=y, sr=sr)
#             print(f"🎵 Audio loaded: {duration:.1f}s")

#             # Cap analysis at 5 minutes (300 s) — keeps it fast for long videos
#             MAX_SECONDS = 300
#             if duration > MAX_SECONDS:
#                 print(f"⚠️  Capping analysis at {MAX_SECONDS}s (full duration: {duration:.0f}s)")
#                 y_analysis = y[:MAX_SECONDS * sr]
#                 analysis_duration = MAX_SECONDS
#             else:
#                 y_analysis = y
#                 analysis_duration = duration

#             # ── Step 3: Transcribe with Whisper ─────────────────────────────
#             print("📝 Transcribing with Whisper (base)...")
#             whisper_result = self.model.transcribe(
#                 audio_path,
#                 language="en",
#                 fp16=False,
#                 condition_on_previous_text=True,   # better coherence for speeches
#                 task="transcribe",
#                 verbose=False,
#             )
#             transcript = whisper_result["text"].strip()
#             word_count = len(transcript.split())
#             print(f"✅ Transcribed {word_count} words")

#             # ── Step 4: Feature extraction ───────────────────────────────────
#             rms                = librosa.feature.rms(y=y_analysis)[0]
#             spectral_centroids = librosa.feature.spectral_centroid(y=y_analysis, sr=sr)[0]
#             zcr                = librosa.feature.zero_crossing_rate(y=y_analysis)[0]

#             volume_score      = self._volume_score(rms)
#             clarity_score     = self._clarity_score(spectral_centroids, zcr)
#             pace_score        = self._pace_score(word_count, analysis_duration)
#             tone_score        = self._tone_score(spectral_centroids)
#             consistency_score = self._consistency_score(rms)

#             overall = round(
#                 volume_score * 0.20 + clarity_score * 0.25 +
#                 pace_score   * 0.25 + tone_score    * 0.15 +
#                 consistency_score * 0.15,
#                 1
#             )

#             speech = self._speech_patterns(transcript, rms)
#             wpm    = int((word_count / analysis_duration) * 60) if analysis_duration else 0

#             return {
#                 "score":       overall,
#                 "transcript":  transcript,
#                 "feedback":    self._feedback(overall, speech, wpm, word_count, analysis_duration),
#                 "recommendations": self._recommendations(overall, speech, np.mean(rms)),
#                 "detailed_metrics": {
#                     "volume_score":        volume_score,
#                     "clarity_score":       clarity_score,
#                     "pace_score":          pace_score,
#                     "tone_score":          tone_score,
#                     "consistency_score":   consistency_score,
#                     "words_per_minute":    wpm,
#                     "filler_word_count":   speech["filler_words"]["count"],
#                     "pause_effectiveness": speech["pause_analysis"]["score"],
#                     "audio_duration":      analysis_duration,
#                     "word_count":          word_count,
#                 },
#             }

#         finally:
#             # Always clean up the temporary WAV file
#             if tmp_wav and os.path.exists(tmp_wav):
#                 os.unlink(tmp_wav)

#     # ── scoring ──────────────────────────────────────────────────────────────

#     def _volume_score(self, rms):
#         avg = float(np.mean(rms))
#         if 0.015 <= avg <= 0.08: return 8.0
#         if avg < 0.008:           return 3.0
#         if avg > 0.15:            return 4.0
#         return 6.0

#     def _clarity_score(self, sc, zcr):
#         avg_sc  = float(np.mean(sc))
#         avg_zcr = float(np.mean(zcr))
#         base    = min(avg_sc / 4000 * 6, 6.0)
#         if avg_zcr > 0.08: base -= 2.0
#         elif avg_zcr < 0.03: base += 1.0
#         return max(base + 4.0, 1.0)

#     def _pace_score(self, wc, dur):
#         if not dur: return 5.0
#         wpm = (wc / dur) * 60
#         if   140 <= wpm <= 160: return 9.0
#         elif 130 <= wpm <= 170: return 8.0
#         elif 120 <= wpm <= 180: return 7.0
#         elif 110 <= wpm <= 190: return 6.0
#         elif 100 <= wpm <= 200: return 5.0
#         elif wpm < 100:         return 4.0
#         return 3.0

#     def _tone_score(self, sc):
#         var = float(np.var(sc))
#         if var > 500000: return 8.0
#         if var > 200000: return 6.0
#         if var > 50000:  return 4.0
#         return 2.0

#     def _consistency_score(self, rms):
#         var = float(np.var(rms))
#         if var < 0.00005: return 9.0
#         if var < 0.0001:  return 7.0
#         if var < 0.0005:  return 5.0
#         if var < 0.001:   return 3.0
#         return 1.0

#     def _speech_patterns(self, transcript: str, rms: np.ndarray) -> Dict:
#         fillers      = {"um", "uh", "like", "you know", "so", "actually", "basically", "literally"}
#         words        = transcript.lower().split()
#         found        = [w for w in words if w in fillers]
#         filler_ratio = len(found) / max(len(words), 1)

#         silent      = int(np.sum(rms < 0.01))
#         pause_ratio = silent / max(len(rms), 1)

#         filler_score = (9.0 if filler_ratio < 0.01 else
#                         7.0 if filler_ratio < 0.02 else
#                         5.0 if filler_ratio < 0.04 else 3.0)
#         pause_score  = (8.0 if 0.1 <= pause_ratio <= 0.25 else
#                         6.0 if 0.05 <= pause_ratio <= 0.3 else 4.0)

#         return {
#             "filler_words":   {"count": len(found), "words": found, "ratio": filler_ratio, "score": filler_score},
#             "pause_analysis": {"pause_ratio": pause_ratio, "score": pause_score},
#         }

#     def _feedback(self, score, sp, wpm, wc, dur):
#         fc = sp["filler_words"]["count"]
#         if score >= 8.0:
#             return f"Excellent vocal delivery. Pace {wpm} WPM is ideal; {fc} filler words detected."
#         if score >= 6.0:
#             issues = []
#             if wpm < 130: issues.append("pace slightly slow")
#             elif wpm > 170: issues.append("pace slightly fast")
#             if fc > 3: issues.append(f"{fc} filler words")
#             return ("Solid delivery. " +
#                     ("; ".join(issues) + " — refine these for a polished result." if issues
#                      else "Minor refinements recommended."))
#         if score >= 4.0:
#             return f"Delivery needs work. Pace: {wpm} WPM, filler words: {fc}. Focus on pace control and reducing fillers."
#         return "Fundamental vocal skills require development. Prioritise pace, clarity, and reducing filler words."

#     def _recommendations(self, score, sp, avg_rms):
#         recs = []
#         fc = sp["filler_words"]["count"]
#         if fc > 5:
#             recs.append("Record yourself and count filler words — pause silently instead of saying 'um' or 'uh'.")
#         if score < 7.0:
#             recs.append("Use a metronome app at 140–160 BPM to develop natural speech rhythm.")
#         if avg_rms < 0.01:
#             recs.append("Project your voice more — imagine speaking to someone 10 feet away.")
#         if sp["pause_analysis"]["score"] < 6.0:
#             recs.append("Insert deliberate 2-second pauses before key points for emphasis.")
#         if score < 5.0:
#             recs.append("Read aloud for 10 minutes daily to build vocal stamina and consistency.")
#         return recs[:3]

#     def _get_fallback_analysis(self):
#         return {
#             "score": 5.0,
#             "transcript": "",
#             "feedback": "Audio analysis could not be completed. Check that ffmpeg is installed and the video file is not corrupted.",
#             "recommendations": [
#                 "Install ffmpeg: https://ffmpeg.org/download.html (required for MP4 audio extraction).",
#                 "Ensure the video file is a valid MP4/MOV/AVI with an audio track.",
#                 "Speak clearly with minimal background noise.",
#             ],
#         }