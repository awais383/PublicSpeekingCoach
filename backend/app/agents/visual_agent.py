import cv2
import numpy as np
from typing import Dict, Any, List
import asyncio
import concurrent.futures

class VisualAnalysisAgent:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

    async def analyze(self, video_path: str) -> Dict[str, Any]:
        try:
            print("🔍 Starting visual analysis...")
            # Run CPU-bound OpenCV work in thread pool so it doesn't block async loop
            loop = asyncio.get_event_loop()
            result = await asyncio.wait_for(
                loop.run_in_executor(self._executor, self._analyze_sync, video_path),
                timeout=60  # hard timeout: 60s max
            )
            return result
        except asyncio.TimeoutError:
            print("⚠️ Visual analysis timed out — using fallback")
            return self._get_fallback_analysis()
        except Exception as e:
            print(f"❌ Visual analysis failed: {e}")
            return self._get_fallback_analysis()

    def _analyze_sync(self, video_path: str) -> Dict[str, Any]:
        """Synchronous analysis — runs in thread pool."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return self._get_fallback_analysis()

        fps        = cap.get(cv2.CAP_PROP_FPS) or 25
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration   = total_frames / fps

        # ── SPEED FIX 1: sample at most 40 frames regardless of video length ──
        MAX_SAMPLES   = 40
        sample_interval = max(int(total_frames / MAX_SAMPLES), 1)

        brightness_values, face_detections, gaze_analysis, motion_scores = [], [], [], []
        prev_gray = None
        frame_idx = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % sample_interval == 0:
                # ── SPEED FIX 2: resize to 320×240 before any processing ──
                small = cv2.resize(frame, (320, 240))
                gray  = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

                brightness_values.append(float(np.mean(gray)))

                # Face detection on small frame
                faces = self.face_cascade.detectMultiScale(gray, 1.1, 4, minSize=(30, 30))
                detected = len(faces) > 0
                face_detections.append(detected)

                if detected:
                    x, y, w, h = faces[0]
                    cx = x + w // 2
                    gaze_quality = 1.0 if abs(cx - 160) < 64 else 0.5
                else:
                    gaze_quality = 0.0
                gaze_analysis.append(gaze_quality)

                if prev_gray is not None:
                    diff   = cv2.absdiff(prev_gray, gray)
                    motion = float(np.mean(diff))
                    motion_scores.append(motion)

                prev_gray = gray

            frame_idx += 1

        cap.release()

        frame_analysis = {
            "brightness_values": brightness_values,
            "stability_scores": [1.0 / (1.0 + m) for m in motion_scores],
            "face_detections":   face_detections,
            "motion_scores":     motion_scores,
            "gaze_analysis":     gaze_analysis,
        }
        video_props = {"fps": fps, "duration_seconds": duration, "total_frames": total_frames}

        lighting       = self._calculate_lighting_score(brightness_values)
        stability      = self._calculate_stability_score(frame_analysis["stability_scores"])
        face_presence  = self._calculate_face_presence_score(face_detections)
        posture        = self._calculate_posture_score(face_detections, motion_scores)
        eye_contact    = self._calculate_eye_contact_score(face_detections, gaze_analysis)
        gesture        = self._calculate_gesture_score(motion_scores)
        overall        = self._calculate_overall_visual_score(
            lighting, stability, face_presence, posture, eye_contact, gesture
        )

        return {
            "score":        overall,
            "feedback":     self._generate_feedback(overall, frame_analysis),
            "recommendations": self._generate_recommendations(overall, frame_analysis),
            "detailed_metrics": {
                "lighting_score":      lighting,
                "stability_score":     stability,
                "face_presence_score": face_presence,
                "posture_score":       posture,
                "eye_contact_score":   eye_contact,
                "gesture_score":       gesture,
                "frames_analyzed":     len(brightness_values),
                "face_detection_rate": f"{sum(face_detections)/max(len(face_detections),1)*100:.1f}%",
            },
        }

    # ── scoring helpers (unchanged logic) ───────────────────────────────────

    def _calculate_lighting_score(self, vals):
        if not vals: return 5.0
        avg = np.mean(vals)
        if 100 <= avg <= 200: return min(8.0 + (avg - 100) / 100, 10.0)
        if avg < 50:  return 3.0
        if avg > 230: return 4.0
        return 6.0

    def _calculate_stability_score(self, scores):
        if not scores: return 5.0
        return float(min(np.mean(scores) * 10, 10.0))

    def _calculate_face_presence_score(self, dets):
        if not dets: return 3.0
        return float(sum(dets) / len(dets) * 10)

    def _calculate_posture_score(self, dets, motion):
        if not dets: return 3.0
        base = sum(dets) / len(dets) * 8.0
        if motion and np.mean(motion) > 20: base -= 2.0
        return max(base, 1.0)

    def _calculate_eye_contact_score(self, dets, gaze):
        if not gaze: return 5.0
        det_rate = sum(dets) / len(dets) if dets else 0
        return float(np.mean(gaze) * det_rate * 10)

    def _calculate_gesture_score(self, motion):
        if not motion: return 5.0
        avg = np.mean(motion)
        if 10 <= avg <= 30: return 8.0
        if avg < 5:  return 4.0
        if avg > 50: return 3.0
        return 6.0

    def _calculate_overall_visual_score(self, lighting, stability, face, posture, eye, gesture):
        return round(
            lighting  * 0.15 + stability * 0.10 + face    * 0.20 +
            posture   * 0.15 + eye       * 0.25 + gesture * 0.15,
            1
        )

    def _generate_feedback(self, score, fa):
        det_rate  = sum(fa["face_detections"]) / max(len(fa["face_detections"]), 1)
        avg_gaze  = float(np.mean(fa["gaze_analysis"])) if fa["gaze_analysis"] else 0
        avg_motion= float(np.mean(fa["motion_scores"])) if fa["motion_scores"] else 0
        if score >= 8.0:
            return f"Excellent visual presence. Face visible {det_rate*100:.0f}% of the time with strong eye contact and confident posture."
        if score >= 6.0:
            parts = []
            if det_rate < 0.8: parts.append(f"face visibility low ({det_rate*100:.0f}%)")
            if avg_gaze  < 0.7: parts.append("eye contact inconsistent")
            if avg_motion > 30: parts.append("too much movement")
            if avg_motion < 10: parts.append("too little gesture")
            return "Good foundation. Areas to improve: " + "; ".join(parts) + "." if parts else "Good visual presence overall."
        if score >= 4.0:
            return f"Visual delivery needs work. Face detected {det_rate*100:.0f}% of frames. Focus on camera engagement and stable posture."
        return "Fundamental visual presence issues. Prioritise camera positioning, lighting, and stable framing."

    def _generate_recommendations(self, score, fa):
        recs = []
        avg_gaze  = float(np.mean(fa["gaze_analysis"])) if fa["gaze_analysis"] else 0
        det_rate  = sum(fa["face_detections"]) / max(len(fa["face_detections"]), 1)
        avg_motion= float(np.mean(fa["motion_scores"])) if fa["motion_scores"] else 0
        if avg_gaze  < 0.7: recs.append("Maintain eye contact with the camera lens for 3–5 seconds at a time.")
        if det_rate  < 0.8: recs.append("Ensure your face is fully visible and well-lit in the frame.")
        if avg_motion < 10: recs.append("Use natural hand gestures to emphasise key points.")
        if avg_motion > 30: recs.append("Reduce excessive movement — aim for deliberate, controlled gestures.")
        if score     < 6.0: recs.append("Record practice sessions and review your body language.")
        return recs[:3]

    def _get_fallback_analysis(self):
        return {
            "score": 5.0,
            "feedback": "Visual analysis could not be completed.",
            "recommendations": [
                "Ensure video is in MP4/MOV/AVI format.",
                "Record with good lighting and stable camera.",
                "Face the camera directly."
            ],
        }





# import cv2
# import numpy as np
# from typing import Dict, Any, List
# import os

# class VisualAnalysisAgent:
#     def __init__(self):
#         # Load face detector
#         self.face_cascade = cv2.CascadeClassifier(
#             cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
#         )
    
#     async def analyze(self, video_path: str) -> Dict[str, Any]:
#         """Comprehensive visual analysis using the detailed prompt guidelines"""
#         try:
#             print("🔍 Starting visual analysis...")
            
#             # Extract video properties
#             video_props = self._extract_video_properties(video_path)
            
#             # Analyze frames
#             frame_analysis = await self._analyze_frames(video_path)
            
#             # Calculate scores
#             lighting_score = self._calculate_lighting_score(frame_analysis['brightness_values'])
#             stability_score = self._calculate_stability_score(frame_analysis['stability_scores'])
#             face_presence_score = self._calculate_face_presence_score(frame_analysis['face_detections'])
#             posture_score = self._calculate_posture_score(frame_analysis['face_detections'], frame_analysis['motion_scores'])
#             eye_contact_score = self._calculate_eye_contact_score(frame_analysis['face_detections'], frame_analysis['gaze_analysis'])
#             gesture_score = self._calculate_gesture_score(frame_analysis['motion_scores'])
            
#             # Overall visual score (weighted average)
#             overall_visual_score = self._calculate_overall_visual_score(
#                 lighting_score, stability_score, face_presence_score, 
#                 posture_score, eye_contact_score, gesture_score
#             )
            
#             # Generate comprehensive feedback based on prompt guidelines
#             feedback = self._generate_comprehensive_visual_feedback(
#                 overall_visual_score, frame_analysis, video_props
#             )
            
#             recommendations = self._generate_visual_recommendations(
#                 overall_visual_score, frame_analysis
#             )
            
#             return {
#                 "score": overall_visual_score,
#                 "feedback": feedback,
#                 "recommendations": recommendations,
#                 "detailed_metrics": {
#                     "lighting_score": lighting_score,
#                     "stability_score": stability_score,
#                     "face_presence_score": face_presence_score,
#                     "posture_score": posture_score,
#                     "eye_contact_score": eye_contact_score,
#                     "gesture_score": gesture_score,
#                     "frames_analyzed": len(frame_analysis['brightness_values']),
#                     "face_detection_rate": f"{sum(frame_analysis['face_detections'])/len(frame_analysis['face_detections'])*100:.1f}%" if frame_analysis['face_detections'] else "0%"
#                 }
#             }
            
#         except Exception as e:
#             print(f"❌ Visual analysis failed: {e}")
#             return self._get_fallback_analysis()
    
#     def _extract_video_properties(self, video_path: str) -> Dict[str, Any]:
#         """Extract basic video properties"""
#         cap = cv2.VideoCapture(video_path)
#         if not cap.isOpened():
#             return {}
        
#         fps = cap.get(cv2.CAP_PROP_FPS)
#         total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
#         width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
#         height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
#         duration = total_frames / fps if fps > 0 else 0
        
#         cap.release()
        
#         return {
#             "fps": fps,
#             "total_frames": total_frames,
#             "resolution": f"{width}x{height}",
#             "duration_seconds": duration
#         }
    
#     async def _analyze_frames(self, video_path: str) -> Dict[str, List]:
#         """Analyze sampled frames from the video"""
#         cap = cv2.VideoCapture(video_path)
#         if not cap.isOpened():
#             return {"brightness_values": [], "stability_scores": [], "face_detections": [], "motion_scores": [], "gaze_analysis": []}
        
#         brightness_values = []
#         stability_scores = []
#         face_detections = []
#         motion_scores = []
#         gaze_analysis = []  # Simplified gaze analysis
        
#         frame_count = 0
#         prev_frame = None
#         sample_rate = 30  # Analyze every 30th frame
        
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 break
                
#             if frame_count % sample_rate == 0:
#                 # Convert to grayscale for analysis
#                 gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
#                 # Brightness analysis
#                 brightness = np.mean(gray)
#                 brightness_values.append(brightness)
                
#                 # Face detection and basic gaze analysis
#                 faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
#                 face_detected = len(faces) > 0
#                 face_detections.append(face_detected)
                
#                 # Simple gaze estimation (face position in frame)
#                 if face_detected:
#                     x, y, w, h = faces[0]
#                     frame_center_x = gray.shape[1] // 2
#                     face_center_x = x + w // 2
#                     # If face is near center, assume good eye contact
#                     gaze_quality = 1.0 if abs(face_center_x - frame_center_x) < gray.shape[1] * 0.2 else 0.5
#                     gaze_analysis.append(gaze_quality)
#                 else:
#                     gaze_analysis.append(0.0)
                
#                 # Stability analysis (frame-to-frame difference)
#                 if prev_frame is not None:
#                     diff = cv2.absdiff(prev_frame, gray)
#                     motion = np.mean(diff)
#                     motion_scores.append(motion)
#                     stability = 1.0 / (1.0 + motion)  # Inverse of motion = stability
#                     stability_scores.append(stability)
                
#                 prev_frame = gray.copy()
            
#             frame_count += 1
        
#         cap.release()
#         return {
#             "brightness_values": brightness_values,
#             "stability_scores": stability_scores,
#             "face_detections": face_detections,
#             "motion_scores": motion_scores,
#             "gaze_analysis": gaze_analysis
#         }
    
#     def _calculate_lighting_score(self, brightness_values: List[float]) -> float:
#         """Calculate lighting quality score"""
#         if not brightness_values:
#             return 5.0
        
#         avg_brightness = np.mean(brightness_values)
#         # Ideal brightness range: 100-200 (out of 255)
#         if 100 <= avg_brightness <= 200:
#             return 8.0 + min((avg_brightness - 100) / 100, 2.0)
#         elif avg_brightness < 50:
#             return 3.0  # Too dark
#         elif avg_brightness > 230:
#             return 4.0  # Too bright/overexposed
#         else:
#             return 6.0  # Acceptable
    
#     def _calculate_stability_score(self, stability_scores: List[float]) -> float:
#         """Calculate camera stability score"""
#         if not stability_scores:
#             return 5.0
#         return min(np.mean(stability_scores) * 10, 10.0)
    
#     def _calculate_face_presence_score(self, face_detections: List[bool]) -> float:
#         """Calculate face presence score"""
#         if not face_detections:
#             return 3.0
#         face_percentage = sum(face_detections) / len(face_detections)
#         return face_percentage * 10.0
    
#     def _calculate_posture_score(self, face_detections: List[bool], motion_scores: List[float]) -> float:
#         """Calculate posture score based on face presence and motion"""
#         if not face_detections:
#             return 3.0
        
#         face_percentage = sum(face_detections) / len(face_detections)
#         base_score = face_percentage * 8.0
        
#         # Reduce score if too much motion (fidgeting)
#         if motion_scores and np.mean(motion_scores) > 20:
#             base_score -= 2.0
        
#         return max(base_score, 1.0)
    
#     def _calculate_eye_contact_score(self, face_detections: List[bool], gaze_analysis: List[float]) -> float:
#         """Calculate eye contact score"""
#         if not gaze_analysis:
#             return 5.0
        
#         avg_gaze_quality = np.mean(gaze_analysis)
#         face_detection_rate = sum(face_detections) / len(face_detections) if face_detections else 0
        
#         return (avg_gaze_quality * face_detection_rate) * 10.0
    
#     def _calculate_gesture_score(self, motion_scores: List[float]) -> float:
#         """Calculate gesture effectiveness score"""
#         if not motion_scores:
#             return 5.0
        
#         avg_motion = np.mean(motion_scores)
#         # Moderate motion suggests natural gestures
#         if 10 <= avg_motion <= 30:
#             return 8.0
#         elif avg_motion < 5:
#             return 4.0  # Too static
#         elif avg_motion > 50:
#             return 3.0  # Too much movement
#         else:
#             return 6.0
    
#     def _calculate_overall_visual_score(self, lighting: float, stability: float, face_presence: float, 
#                                      posture: float, eye_contact: float, gesture: float) -> float:
#         """Calculate weighted overall visual score"""
#         weights = {
#             'lighting': 0.15,
#             'stability': 0.10,
#             'face_presence': 0.20,
#             'posture': 0.15,
#             'eye_contact': 0.25,
#             'gesture': 0.15
#         }
        
#         total_score = (
#             lighting * weights['lighting'] +
#             stability * weights['stability'] +
#             face_presence * weights['face_presence'] +
#             posture * weights['posture'] +
#             eye_contact * weights['eye_contact'] +
#             gesture * weights['gesture']
#         )
        
#         return round(total_score, 1)
    
#     def _generate_comprehensive_visual_feedback(self, overall_score: float, frame_analysis: Dict, video_props: Dict) -> str:
#         """Generate detailed visual feedback based on prompt guidelines"""
        
#         face_detection_rate = sum(frame_analysis['face_detections']) / len(frame_analysis['face_detections']) if frame_analysis['face_detections'] else 0
#         avg_gaze_quality = np.mean(frame_analysis['gaze_analysis']) if frame_analysis['gaze_analysis'] else 0
#         avg_motion = np.mean(frame_analysis['motion_scores']) if frame_analysis['motion_scores'] else 0
        
#         if overall_score >= 8.0:
#             return f"Excellent visual presence with strong camera engagement. Your face was clearly visible {face_detection_rate*100:.0f}% of the time with consistent eye contact towards the camera. Posture appears confident and gestures appear natural and purposeful, enhancing your message delivery effectively."
        
#         elif overall_score >= 6.0:
#             feedback = f"Good visual foundation with room for refinement. "
#             if face_detection_rate < 0.8:
#                 feedback += f"Face visibility was inconsistent (visible {face_detection_rate*100:.0f}% of frames). "
#             if avg_gaze_quality < 0.7:
#                 feedback += "Eye contact with the camera needs more consistency - you appear to look away frequently. "
#             if avg_motion < 10:
#                 feedback += "Body movement is minimal; consider using more natural gestures to emphasize points. "
#             if avg_motion > 30:
#                 feedback += "Some excessive movement detected; work on maintaining a stable, confident presence. "
#             feedback += "Overall presence is adequate but would benefit from more deliberate visual engagement."
#             return feedback
        
#         elif overall_score >= 4.0:
#             feedback = "Visual delivery needs significant improvement. "
#             if face_detection_rate < 0.5:
#                 feedback += f"Face is rarely visible ({face_detection_rate*100:.0f}% detection rate), making connection difficult. "
#             if avg_gaze_quality < 0.4:
#                 feedback += "Minimal eye contact with camera observed. "
#             feedback += "Posture and gestures appear underutilized or inconsistent. Focus on maintaining direct camera engagement and using purposeful body language."
#             return feedback
        
#         else:
#             return "Visual presence requires fundamental development. Face visibility is minimal, eye contact with camera is inconsistent, and body language does not support the message. Priority should be given to establishing basic camera presence and confident posture."
    
#     def _generate_visual_recommendations(self, overall_score: float, frame_analysis: Dict) -> List[str]:
#         """Generate actionable visual recommendations"""
#         recommendations = []
        
#         face_detection_rate = sum(frame_analysis['face_detections']) / len(frame_analysis['face_detections']) if frame_analysis['face_detections'] else 0
#         avg_gaze_quality = np.mean(frame_analysis['gaze_analysis']) if frame_analysis['gaze_analysis'] else 0
#         avg_motion = np.mean(frame_analysis['motion_scores']) if frame_analysis['motion_scores'] else 0
        
#         # Eye contact recommendations
#         if avg_gaze_quality < 0.7:
#             recommendations.append("Practice maintaining eye contact with the camera lens for 3-5 seconds at a time")
#             recommendations.append("Position your camera at eye level to create more natural eye contact")
        
#         # Posture and presence recommendations
#         if face_detection_rate < 0.8:
#             recommendations.append("Ensure your face is clearly visible in the frame and well-lit")
#             recommendations.append("Sit or stand straight, facing the camera directly with shoulders relaxed")
        
#         # Gesture recommendations
#         if avg_motion < 10:
#             recommendations.append("Incorporate natural hand gestures to emphasize key points - practice in front of a mirror")
#         elif avg_motion > 30:
#             recommendations.append("Reduce excessive movement - practice speaking with more controlled, deliberate gestures")
        
#         # General recommendations based on score
#         if overall_score < 6.0:
#             recommendations.append("Record practice sessions and watch them back to improve self-awareness of body language")
#             recommendations.append("Use the 'rule of thirds' for framing - position yourself slightly off-center for more dynamic presence")
        
#         return recommendations[:3]  # Return top 3 recommendations
    
#     def _get_fallback_analysis(self) -> Dict[str, Any]:
#         """Fallback analysis when video processing fails"""
#         return {
#             "score": 5.0,
#             "feedback": "Visual analysis could not be completed due to technical issues with the video file.",
#             "recommendations": [
#                 "Ensure the video file is in a supported format (MP4, MOV, AVI)",
#                 "Check that the video contains clear visual content",
#                 "Try recording with better lighting and stable camera positioning"
#             ]
#         }