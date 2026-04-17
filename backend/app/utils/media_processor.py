import os
import tempfile
import base64
import cv2
import aiofiles
from typing import List
import subprocess
import shutil

class MediaProcessor:
    @staticmethod
    async def extract_frames(video_path: str, num_frames: int = 5) -> List[str]:
        """Extract key frames from video and convert to base64"""
        try:
            cap = cv2.VideoCapture(video_path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            frame_interval = max(total_frames // num_frames, 1)
            
            frames = []
            frame_count = 0
            
            while len(frames) < num_frames and frame_count < total_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                if frame_count % frame_interval == 0:
                    # Convert frame to base64
                    _, buffer = cv2.imencode('.jpg', frame)
                    frame_base64 = base64.b64encode(buffer).decode('utf-8')
                    frames.append(frame_base64)
                
                frame_count += 1
            
            cap.release()
            return frames
        except Exception as e:
            print(f"Frame extraction error: {e}")
            return []

    @staticmethod
    async def extract_audio(video_path: str) -> str:
        """Extract audio from video file using ffmpeg"""
        try:
            # Check if ffmpeg is available
            if not shutil.which('ffmpeg'):
                raise Exception("ffmpeg not found in PATH")
            
            audio_path = video_path.replace('.mp4', '.wav')
            
            # Use subprocess to call ffmpeg directly (more reliable than moviepy)
            command = [
                'ffmpeg',
                '-i', video_path,
                '-vn',  # no video
                '-acodec', 'pcm_s16le',
                '-ar', '16000',
                '-ac', '1',
                '-y',  # overwrite output file
                audio_path
            ]
            
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode != 0:
                raise Exception(f"ffmpeg failed: {result.stderr}")
            
            return audio_path
        except Exception as e:
            print(f"Audio extraction error: {e}")
            # Fallback: return the video path (audio analysis will use the video file)
            return video_path

    @staticmethod
    async def save_uploaded_file(file_content: bytes, filename: str) -> str:
        """Save uploaded file to temporary location"""
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, filename)
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_content)
        
        return file_path