from typing import Any, Protocol


class RecommendationEngine(Protocol):
    """Interface allowing future ML model replacement without changing callers."""

    def analyze(self, attempts: list[dict[str, Any]]) -> dict[str, Any]: ...


class RuleBasedRecommendationEngine:
    """Rule-based topic performance analyzer and revision recommender (FR-08, FR-09).

    Rules (SRS 3.9):
    - Weak topic: >= 5 answered questions and accuracy < 60%
    - Strong topic: >= 5 answered questions and accuracy >= 80%
    - Less than 5 answered questions: classified as 'not_enough_data'
    """

    MIN_QUESTIONS_FOR_JUDGEMENT = 5
    WEAK_THRESHOLD = 0.60
    STRONG_THRESHOLD = 0.80

    def analyze(self, attempts: list[dict[str, Any]]) -> dict[str, Any]:
        topic_totals: dict[str, dict[str, int]] = {}

        for attempt in attempts:
            if attempt.get("status") != "submitted":
                continue
            for resp in attempt.get("responses") or []:
                topic = str(resp.get("topic") or "General").strip() or "General"
                bucket = topic_totals.setdefault(topic, {"correct": 0, "total": 0})
                bucket["total"] += 1
                if resp.get("is_correct"):
                    bucket["correct"] += 1

        topic_stats: list[dict[str, Any]] = []
        weak_topics: list[str] = []
        strong_topics: list[str] = []
        recommendations: list[dict[str, Any]] = []

        for topic, counts in sorted(topic_totals.items()):
            total = counts["total"]
            correct = counts["correct"]
            accuracy = round((correct / total) * 100, 1) if total > 0 else 0.0

            if total < self.MIN_QUESTIONS_FOR_JUDGEMENT:
                classification = "not_enough_data"
            elif (correct / total) < self.WEAK_THRESHOLD:
                classification = "weak"
                weak_topics.append(topic)
                recommendations.append(
                    {
                        "topic": topic,
                        "priority": "high",
                        "accuracy": accuracy,
                        "message": f"Accuracy in {topic} is {accuracy}% ({correct}/{total}).",
                        "actions": [
                            {
                                "type": "summary",
                                "label": "Review Summary Notes",
                                "route": "/summaries",
                            },
                            {
                                "type": "flashcards",
                                "label": "Practice Flashcards",
                                "route": "/flashcards",
                            },
                            {"type": "quiz", "label": "Retake Topic Quiz", "route": "/quizzes"},
                        ],
                    }
                )
            elif (correct / total) >= self.STRONG_THRESHOLD:
                classification = "strong"
                strong_topics.append(topic)
            else:
                classification = "moderate"
                recommendations.append(
                    {
                        "topic": topic,
                        "priority": "medium",
                        "accuracy": accuracy,
                        "message": f"Solidify {topic} (currently {accuracy}%).",
                        "actions": [
                            {
                                "type": "flashcards",
                                "label": "Quick Flashcard Review",
                                "route": "/flashcards",
                            },
                            {
                                "type": "quiz",
                                "label": "Practice Medium/Hard Quiz",
                                "route": "/quizzes",
                            },
                        ],
                    }
                )

            topic_stats.append(
                {
                    "topic": topic,
                    "correct": correct,
                    "total": total,
                    "accuracy": accuracy,
                    "classification": classification,
                }
            )

        return {
            "topic_stats": topic_stats,
            "weak_topics": weak_topics,
            "strong_topics": strong_topics,
            "recommendations": recommendations,
        }


def get_recommendation_engine() -> RecommendationEngine:
    return RuleBasedRecommendationEngine()
