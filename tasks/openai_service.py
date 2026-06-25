import json
import logging
from datetime import date, timedelta
from django.conf import settings

logger = logging.getLogger(__name__)


def get_ai_suggestions(title: str, description: str = '') -> dict:
    """
    Calls OpenAI API to auto-categorize a task, assign priority,
    and suggest a deadline using prompt engineering.

    Returns a dict with keys: category, priority, deadline_days, reasoning
    Falls back gracefully if API key is missing or call fails.
    """
    if not settings.OPENAI_API_KEY:
        return _fallback_suggestions(title)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        prompt = f"""You are a smart task management assistant. Analyze the task below and respond ONLY with valid JSON.

Task title: {title}
Task description: {description if description else 'Not provided'}

Respond with exactly this JSON structure:
{{
  "category": "<one of: Work, Personal, Health, Finance, Learning, Shopping, Home, Other>",
  "priority": "<one of: low, medium, high, urgent>",
  "deadline_days": <integer from 1 to 30 — how many days from today to suggest as deadline>,
  "reasoning": "<one sentence explaining your priority and deadline choice>"
}}

Rules:
- urgent = needs to be done today or tomorrow
- high = within 3 days
- medium = within a week
- low = flexible, more than a week
Only output the JSON. No extra text."""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=200,
        )

        raw = response.choices[0].message.content.strip()
        data = json.loads(raw)

        # Validate and sanitize response
        valid_priorities = {'low', 'medium', 'high', 'urgent'}
        valid_categories = {'Work', 'Personal', 'Health', 'Finance', 'Learning', 'Shopping', 'Home', 'Other'}

        priority = data.get('priority', 'medium')
        if priority not in valid_priorities:
            priority = 'medium'

        category = data.get('category', 'Other')
        if category not in valid_categories:
            category = 'Other'

        deadline_days = int(data.get('deadline_days', 7))
        deadline_days = max(1, min(deadline_days, 30))
        suggested_deadline = date.today() + timedelta(days=deadline_days)

        return {
            'category': category,
            'priority': priority,
            'suggested_deadline': suggested_deadline,
            'ai_suggestion': data.get('reasoning', ''),
        }

    except json.JSONDecodeError as e:
        logger.warning(f"OpenAI returned invalid JSON: {e}")
        return _fallback_suggestions(title)
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        return _fallback_suggestions(title)


def _fallback_suggestions(title: str) -> dict:
    """
    Simple keyword-based fallback when OpenAI is unavailable.
    Used in tests and when OPENAI_API_KEY is not set.
    """
    title_lower = title.lower()

    if any(w in title_lower for w in ['urgent', 'asap', 'deadline', 'emergency', 'critical']):
        priority = 'urgent'
        days = 1
    elif any(w in title_lower for w in ['meeting', 'submit', 'send', 'call', 'interview']):
        priority = 'high'
        days = 3
    elif any(w in title_lower for w in ['learn', 'read', 'study', 'practice', 'review']):
        priority = 'low'
        days = 14
    else:
        priority = 'medium'
        days = 7

    if any(w in title_lower for w in ['work', 'project', 'meeting', 'report', 'client']):
        category = 'Work'
    elif any(w in title_lower for w in ['gym', 'workout', 'doctor', 'health', 'medicine']):
        category = 'Health'
    elif any(w in title_lower for w in ['buy', 'purchase', 'order', 'shop']):
        category = 'Shopping'
    elif any(w in title_lower for w in ['learn', 'study', 'course', 'read', 'practice']):
        category = 'Learning'
    else:
        category = 'Personal'

    return {
        'category': category,
        'priority': priority,
        'suggested_deadline': date.today() + timedelta(days=days),
        'ai_suggestion': f'Auto-assigned based on keyword analysis (OpenAI not configured).',
    }
