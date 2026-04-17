from typing import Dict, Any, List
import asyncio
from backend.app.models.schemas import AnalysisState
from backend.app.agents.visual_agent import VisualAnalysisAgent
from backend.app.agents.audio_agent import AudioAnalysisAgent
from backend.app.agents.content_agent import ContentAnalysisAgent

class AnalysisWorkflow:
    def __init__(self):
        self.visual_agent = VisualAnalysisAgent()
        self.audio_agent = AudioAnalysisAgent()
        self.content_agent = ContentAnalysisAgent()

    async def run_analysis(self, session_id: str, video_path: str) -> AnalysisState:
        """Run the complete analysis workflow"""
        try:
            print(f"🔄 Starting analysis workflow for session: {session_id}")

            state = AnalysisState(
                session_id=session_id,
                video_path=video_path,
                status="processing"
            )

            # ── FIX 1: Pass the video path directly to audio_agent ──────────
            # The audio_agent already handles ffmpeg extraction internally.
            # The old media_processor.extract_audio() was causing double-extraction
            # which made the second ffmpeg call fail silently → fallback score 5.0
            print("🎯 Running parallel analyses...")
            visual_task = asyncio.create_task(self.visual_agent.analyze(video_path))
            audio_task  = asyncio.create_task(self.audio_agent.analyze(video_path))  # pass video directly

            visual_analysis, audio_analysis = await asyncio.gather(
                visual_task, audio_task, return_exceptions=True
            )

            if isinstance(visual_analysis, Exception):
                print(f"❌ Visual analysis failed: {visual_analysis}")
                visual_analysis = self.visual_agent._get_fallback_analysis()

            if isinstance(audio_analysis, Exception):
                print(f"❌ Audio analysis failed: {audio_analysis}")
                audio_analysis = self.audio_agent._get_fallback_analysis()

            state.visual_analysis  = visual_analysis
            state.audio_analysis   = audio_analysis

            # Content analysis depends on transcript from audio
            print("📝 Running content analysis...")
            transcript = audio_analysis.get("transcript", "") if isinstance(audio_analysis, dict) else ""
            content_analysis = await self.content_agent.analyze(transcript)
            state.content_analysis = content_analysis

            print("🧠 Synthesizing results...")
            state = await self._synthesize_results(state)

            state.status = "completed"
            print(f"✅ Analysis completed for session: {session_id}")
            return state

        except Exception as e:
            print(f"❌ Analysis workflow failed: {e}")
            raise e

    async def _synthesize_results(self, state: AnalysisState) -> AnalysisState:
        """Synthesize all analysis results into final report"""
        try:
            visual_score  = state.visual_analysis.get("score",  5.0) if state.visual_analysis  else 5.0
            audio_score   = state.audio_analysis.get("score",   5.0) if state.audio_analysis   else 5.0
            content_score = state.content_analysis.get("score", 5.0) if state.content_analysis else 5.0

            # Scores from agents are out of 10
            # Weighted average (still out of 10)
            overall_score_10 = round(
                audio_score   * 0.40 +   # vocal delivery matters most
                content_score * 0.35 +   # message structure
                visual_score  * 0.25,    # visual presence
                1
            )

            # ── FIX 2: Convert to /10 scale for display ─────────────────────
            # Previously the raw /10 score was shown as /100 (e.g. 6.5 → "6/100")
            # Now we keep it as /10 so 6.5 → "6.5/10" which is meaningful
            overall_score = overall_score_10  # out of 10

            print(f"📊 Final scores — audio:{audio_score} content:{content_score} "
                  f"visual:{visual_score} → overall:{overall_score}/10")

            summary = self._generate_overall_summary(
                overall_score, state.visual_analysis,
                state.audio_analysis, state.content_analysis
            )

            all_recommendations = []
            for analysis in [state.audio_analysis, state.content_analysis, state.visual_analysis]:
                if analysis and isinstance(analysis, dict):
                    recs = analysis.get("recommendations", [])
                    if isinstance(recs, list):
                        all_recommendations.extend(recs)

            unique_recommendations = list(dict.fromkeys(all_recommendations))[:5]

            state.final_report = {
                "session_id":      state.session_id,
                "overall_score":   overall_score,        # out of 10
                "score_out_of":    10,                   # explicit so frontend knows the scale
                "visual_analysis": state.visual_analysis,
                "audio_analysis":  state.audio_analysis,
                "content_analysis": state.content_analysis,
                "summary":         summary,
                "recommendations": unique_recommendations,
                "detailed_breakdown": {
                    "audio_score":   audio_score,
                    "content_score": content_score,
                    "visual_score":  visual_score,
                }
            }
            return state

        except Exception as e:
            print(f"❌ Results synthesis failed: {e}")
            state.final_report = {"error": f"Results synthesis failed: {str(e)}"}
            return state

    def _generate_overall_summary(self, overall_score: float, visual_analysis: Dict,
                                  audio_analysis: Dict, content_analysis: Dict) -> str:

        if overall_score >= 8.0:
            return ("Outstanding presentation demonstrating professional-level skills across "
                    "visual delivery, vocal execution, and content effectiveness. Your performance "
                    "shows strong audience connection and message impact.")

        elif overall_score >= 6.0:
            strengths = []
            if visual_analysis  and visual_analysis.get("score",  0) >= 7: strengths.append("visual presence")
            if audio_analysis   and audio_analysis.get("score",   0) >= 7: strengths.append("vocal delivery")
            if content_analysis and content_analysis.get("score", 0) >= 7: strengths.append("content structure")
            strength_text = ", ".join(strengths) if strengths else "foundational skills"
            return (f"Competent presentation with clear strengths in {strength_text}. "
                    "Focus on the specific recommendations to elevate your performance to the next level.")

        elif overall_score >= 4.0:
            return ("Developing presentation with identifiable areas for improvement. "
                    "Consistent practice focusing on the key recommendations will significantly "
                    "enhance your effectiveness.")

        else:
            return ("Fundamental presentation skills require development. Prioritize basic delivery "
                    "techniques and message structure before advancing to more complex aspects.")