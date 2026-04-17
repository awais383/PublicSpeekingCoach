import re
from typing import Dict, Any, List
import numpy as np

class ContentAnalysisAgent:
    def __init__(self):
        self.engagement_indicators = [
            'question', 'important', 'key', 'critical', 'essential', 'crucial',
            'remember', 'focus', 'highlight', 'emphasis', 'significantly',
            'vital', 'major', 'primary', 'fundamental'
        ]
        
        self.structure_indicators = [
            'first', 'second', 'third', 'finally', 'in conclusion',
            'to summarize', 'next', 'then', 'additionally', 'furthermore',
            'moreover', 'therefore', 'consequently', 'as a result'
        ]
        
        self.persuasion_indicators = [
            'should', 'must', 'need to', 'essential', 'critical', 'important',
            'recommend', 'suggest', 'advise', 'urge', 'encourage'
        ]
    
    async def analyze(self, transcript: str) -> Dict[str, Any]:
        """Comprehensive content analysis using detailed prompt guidelines"""
        try:
            print("📝 Starting content analysis...")
            
            words = transcript.split()
            word_count = len(words)
            
            if word_count == 0:
                return self._get_empty_content_analysis()
            
            # Basic content metrics
            sentence_count = self._count_sentences(transcript)
            avg_sentence_length = word_count / max(sentence_count, 1)
            
            # Advanced content analysis
            clarity_analysis = self._analyze_clarity(transcript, words, sentence_count)
            structure_analysis = self._analyze_structure(transcript, sentence_count)
            engagement_analysis = self._analyze_engagement(transcript, word_count)
            persuasion_analysis = self._analyze_persuasiveness(transcript)
            
            # Calculate scores
            clarity_score = clarity_analysis['score']
            structure_score = structure_analysis['score']
            engagement_score = engagement_analysis['score']
            persuasion_score = persuasion_analysis['score']
            
            # Overall content score
            overall_content_score = self._calculate_overall_content_score(
                clarity_score, structure_score, engagement_score, persuasion_score
            )
            
            # Identify key points and message strength
            key_points = self._extract_key_points(transcript)
            message_strength = self._assess_message_strength(transcript, key_points)
            
            # Generate comprehensive feedback
            feedback = self._generate_comprehensive_content_feedback(
                overall_content_score, clarity_analysis, structure_analysis,
                engagement_analysis, persuasion_analysis, word_count, message_strength
            )
            
            recommendations = self._generate_content_recommendations(
                overall_content_score, clarity_analysis, structure_analysis,
                engagement_analysis, persuasion_analysis
            )
            
            return {
                "score": overall_content_score,
                "feedback": feedback,
                "recommendations": recommendations,
                "detailed_metrics": {
                    "clarity_score": clarity_score,
                    "structure_score": structure_score,
                    "engagement_score": engagement_score,
                    "persuasion_score": persuasion_score,
                    "word_count": word_count,
                    "sentence_count": sentence_count,
                    "avg_sentence_length": round(avg_sentence_length, 1),
                    "key_points_count": len(key_points),
                    "message_strength": message_strength
                }
            }
            
        except Exception as e:
            print(f"❌ Content analysis failed: {e}")
            return self._get_fallback_analysis()
    
    def _count_sentences(self, text: str) -> int:
        """Count sentences in the transcript"""
        sentences = re.split(r'[.!?]+', text)
        return len([s for s in sentences if len(s.strip()) > 5])  # Meaningful sentences only
    
    def _analyze_clarity(self, transcript: str, words: List[str], sentence_count: int) -> Dict[str, Any]:
        """Analyze message clarity and comprehension"""
        if not words:
            return {"score": 3.0, "issues": ["No content"], "strengths": []}
        
        score = 5.0
        issues = []
        strengths = []
        
        # Sentence length analysis
        avg_sentence_length = len(words) / max(sentence_count, 1)
        if 12 <= avg_sentence_length <= 25:
            score += 2.0
            strengths.append("Good sentence length for comprehension")
        elif avg_sentence_length > 35:
            score -= 1.5
            issues.append("Sentences are too long and complex")
        elif avg_sentence_length < 8:
            score -= 1.0
            issues.append("Sentences are too brief and underdeveloped")
        
        # Vocabulary complexity (simplified)
        unique_words = set(words)
        unique_ratio = len(unique_words) / len(words)
        if 0.5 <= unique_ratio <= 0.7:
            score += 1.0
            strengths.append("Good vocabulary variety")
        elif unique_ratio < 0.3:
            score -= 1.0
            issues.append("Limited vocabulary variety")
        
        # Repetition detection
        word_freq = {}
        for word in words:
            if len(word) > 4:  # Meaningful words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        repetitive_words = [word for word, count in word_freq.items() if count > 5]
        if repetitive_words:
            score -= 1.0
            issues.append(f"Repetitive use of: {', '.join(repetitive_words[:3])}")
        
        return {
            "score": max(min(score, 10.0), 1.0),
            "issues": issues,
            "strengths": strengths
        }
    
    def _analyze_structure(self, transcript: str, sentence_count: int) -> Dict[str, Any]:
        """Analyze organizational structure and flow"""
        if sentence_count == 0:
            return {"score": 3.0, "structure_indicators_found": 0, "has_closure": False}
        
        score = 5.0
        structure_indicators_found = 0
        
        # Count structure indicators
        transcript_lower = transcript.lower()
        for indicator in self.structure_indicators:
            if indicator in transcript_lower:
                structure_indicators_found += 1
        
        # Score based on structure indicators
        if structure_indicators_found >= 4:
            score += 3.0
        elif structure_indicators_found >= 2:
            score += 1.5
        elif structure_indicators_found == 0:
            score -= 1.0
        
        # Check for clear opening and closing
        sentences = re.split(r'[.!?]+', transcript)
        if len(sentences) >= 3:
            opening_strength = self._assess_opening_strength(sentences[0])
            closing_strength = self._assess_closing_strength(sentences[-2] if len(sentences) > 1 else "")
            
            if opening_strength:
                score += 1.0
            if closing_strength:
                score += 1.0
        
        return {
            "score": max(min(score, 10.0), 1.0),
            "structure_indicators_found": structure_indicators_found,
            "has_closure": closing_strength if 'closing_strength' in locals() else False
        }
    
    def _analyze_engagement(self, transcript: str, word_count: int) -> Dict[str, Any]:
        """Analyze audience engagement and interest level"""
        if word_count == 0:
            return {"score": 3.0, "engagement_indicators_found": 0}
        
        score = 4.0
        engagement_indicators_found = 0
        transcript_lower = transcript.lower()
        
        # Count engagement indicators
        for indicator in self.engagement_indicators:
            if indicator in transcript_lower:
                engagement_indicators_found += 1
        
        # Questions and direct audience address
        question_count = transcript.count('?')
        if question_count > 0:
            engagement_indicators_found += question_count * 2
            score += min(question_count, 3)  # Max 3 points for questions
        
        # Excitement/emphasis indicators
        exclamation_count = transcript.count('!')
        if exclamation_count > 0:
            engagement_indicators_found += exclamation_count
            score += min(exclamation_count, 2)  # Max 2 points for emphasis
        
        # Content length bonus
        if word_count > 150:
            score += 2.0
        elif word_count > 80:
            score += 1.0
        
        # Engagement indicators bonus
        score += min(engagement_indicators_found * 0.5, 3.0)
        
        return {
            "score": max(min(score, 10.0), 1.0),
            "engagement_indicators_found": engagement_indicators_found,
            "question_count": question_count
        }
    
    def _analyze_persuasiveness(self, transcript: str) -> Dict[str, Any]:
        """Analyze persuasive elements and argument strength"""
        transcript_lower = transcript.lower()
        
        score = 5.0
        persuasion_indicators_found = 0
        
        # Count persuasion indicators
        for indicator in self.persuasion_indicators:
            if indicator in transcript_lower:
                persuasion_indicators_found += 1
        
        # Evidence of supporting points (simplified)
        supporting_indicators = ['because', 'since', 'therefore', 'as shown', 'evidence', 'example']
        supporting_points = sum(1 for indicator in supporting_indicators if indicator in transcript_lower)
        
        # Score calculation
        score += min(persuasion_indicators_found * 0.8, 3.0)
        score += min(supporting_points * 0.5, 2.0)
        
        # Check for clear call to action
        call_to_action_phrases = ['should', 'must', 'need to', 'recommend', 'suggest', 'encourage']
        has_call_to_action = any(phrase in transcript_lower for phrase in call_to_action_phrases)
        if has_call_to_action:
            score += 1.0
        
        return {
            "score": max(min(score, 10.0), 1.0),
            "persuasion_indicators_found": persuasion_indicators_found,
            "supporting_points": supporting_points,
            "has_call_to_action": has_call_to_action
        }
    
    def _calculate_overall_content_score(self, clarity: float, structure: float, 
                                       engagement: float, persuasion: float) -> float:
        """Calculate weighted overall content score"""
        weights = {
            'clarity': 0.30,
            'structure': 0.25,
            'engagement': 0.25,
            'persuasion': 0.20
        }
        
        total_score = (
            clarity * weights['clarity'] +
            structure * weights['structure'] +
            engagement * weights['engagement'] +
            persuasion * weights['persuasion']
        )
        
        return round(total_score, 1)
    
    def _assess_opening_strength(self, first_sentence: str) -> bool:
        """Assess the strength of the opening statement"""
        if not first_sentence:
            return False
        
        first_sentence = first_sentence.strip().lower()
        # Strong openings often start with attention-grabbing phrases
        strong_starters = ['imagine', 'what if', 'have you ever', 'today', 'recently']
        return any(first_sentence.startswith(starter) for starter in strong_starters) or len(first_sentence) > 15
    
    def _assess_closing_strength(self, last_sentence: str) -> bool:
        """Assess the strength of the closing statement"""
        if not last_sentence:
            return False
        
        last_sentence = last_sentence.strip().lower()
        # Strong closings often include summary or call to action
        strong_closers = ['in conclusion', 'to summarize', 'therefore', 'finally', 'remember']
        return any(closer in last_sentence for closer in strong_closers) or len(last_sentence) > 20
    
    def _extract_key_points(self, transcript: str) -> List[str]:
        """Extract key points from the transcript"""
        sentences = re.split(r'[.!?]+', transcript)
        key_points = []
        
        # Take meaningful sentences as key points
        for sentence in sentences:
            sentence = sentence.strip()
            if (len(sentence) > 15 and 
                not sentence.startswith(('um', 'uh', 'so', 'like')) and
                len(sentence.split()) >= 5):
                key_points.append(sentence)
        
        return key_points[:5] if key_points else ["Key points could not be clearly identified"]
    
    def _assess_message_strength(self, transcript: str, key_points: List[str]) -> str:
        """Assess overall message strength"""
        if len(key_points) >= 3:
            return "Strong"
        elif len(key_points) >= 2:
            return "Moderate"
        elif len(key_points) >= 1:
            return "Basic"
        else:
            return "Weak"
    
    def _generate_comprehensive_content_feedback(self, overall_score: float, clarity_analysis: Dict,
                                               structure_analysis: Dict, engagement_analysis: Dict,
                                               persuasion_analysis: Dict, word_count: int, 
                                               message_strength: str) -> str:
        """Generate detailed content feedback based on prompt guidelines"""
        
        if overall_score >= 8.0:
            return f"Excellent content with compelling structure and clear messaging. Your {word_count}-word presentation demonstrates strong organizational flow with effective use of structural indicators. Key points are well-defined and supported, creating a persuasive argument with good audience engagement throughout."
        
        elif overall_score >= 6.0:
            feedback = f"Solid content foundation with clear potential for enhancement. "
            feedback += f"Your {word_count}-word message has {message_strength.lower()} core structure "
            
            if clarity_analysis['score'] < 7:
                feedback += "but could benefit from sharper focus and clearer articulation of main ideas. "
            
            if structure_analysis['score'] < 7:
                feedback += "with organizational flow that would improve with stronger transitions. "
            
            if engagement_analysis['score'] < 7:
                feedback += "Audience engagement is adequate but could be heightened with more direct address or rhetorical questions. "
            
            if persuasion_analysis['score'] < 7:
                feedback += "Persuasive elements are present but would be strengthened with more supporting evidence. "
            
            feedback += "The content shows good understanding but needs more polished execution."
            return feedback
        
        elif overall_score >= 4.0:
            feedback = "Content development needs significant attention. "
            feedback += f"With {word_count} words, the message lacks "
            
            issues = []
            if clarity_analysis['score'] < 5:
                issues.append("clear focus")
            if structure_analysis['score'] < 5:
                issues.append("organizational structure")
            if engagement_analysis['score'] < 5:
                issues.append("audience connection")
            if persuasion_analysis['score'] < 5:
                issues.append("persuasive impact")
            
            feedback += ", ".join(issues) + ". "
            feedback += "Key points are underdeveloped and the argument lacks supporting evidence. Focus on creating a clear, structured message before addressing delivery aspects."
            return feedback
        
        else:
            return "Fundamental content development required. The message lacks clear structure, main points are undefined, and persuasive elements are absent. Priority should be given to developing a coherent message with clear beginning, middle, and end before considering advanced presentation techniques."
    
    def _generate_content_recommendations(self, overall_score: float, clarity_analysis: Dict,
                                        structure_analysis: Dict, engagement_analysis: Dict,
                                        persuasion_analysis: Dict) -> List[str]:
        """Generate actionable content recommendations"""
        recommendations = []
        
        # Clarity recommendations
        if clarity_analysis['score'] < 7:
            recommendations.append("Start with a single clear thesis statement and ensure every sentence supports it")
            recommendations.append("Use the 'one idea per sentence' rule to improve clarity and comprehension")
        
        # Structure recommendations
        if structure_analysis['score'] < 7:
            recommendations.append("Apply the 'PREP' method: Point, Reason, Example, Point for each main idea")
            recommendations.append("Use explicit transition words between ideas ('furthermore', 'however', 'consequently')")
        
        # Engagement recommendations
        if engagement_analysis['score'] < 7:
            recommendations.append("Incorporate 1-2 rhetorical questions to engage audience thinking")
            recommendations.append("Start with a surprising statistic or compelling story to capture attention")
        
        # Persuasion recommendations
        if persuasion_analysis['score'] < 7:
            recommendations.append("Support each claim with specific evidence or examples")
            recommendations.append("End with a clear call to action - what should the audience do or remember?")
        
        # General recommendations based on overall score
        if overall_score < 6.0:
            recommendations.append("Practice the 'elevator pitch' version of your content - 30 seconds to convey core message")
            recommendations.append("Record your content and listen back - would it make sense to someone hearing it for the first time?")
        
        return recommendations[:3]  # Return top 3 recommendations
    
    def _get_empty_content_analysis(self) -> Dict[str, Any]:
        """Return analysis for empty content"""
        return {
            "score": 3.0,
            "feedback": "No speech content was detected in the recording. This could indicate audio issues, extremely quiet speech, or a very brief recording.",
            "recommendations": [
                "Ensure you are speaking clearly and at adequate volume",
                "Practice with longer content to develop substantive messaging",
                "Record in a quiet environment with proper microphone placement"
            ]
        }
    
    def _get_fallback_analysis(self) -> Dict[str, Any]:
        """Fallback analysis when content processing fails"""
        return {
            "score": 5.0,
            "feedback": "Content analysis could not be completed due to issues with the speech content or transcription quality.",
            "recommendations": [
                "Ensure clear speech with proper enunciation",
                "Speak at consistent volume and pace for better transcription",
                "Practice with more structured content for clearer analysis"
            ]
        }