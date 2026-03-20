"""Celery Beat schedule configuration for AI OS.

Defines periodic tasks for self-improvement features.
"""

from __future__ import annotations

from celery.schedules import crontab

from ai_os.celery.app import celery_app


# Configure Celery Beat schedule
celery_app.conf.beat_schedule = {
    # Nightly skill optimization (runs at 2:00 AM daily)
    'nightly-skill-optimization': {
        'task': 'ai_os.improvement.celery_tasks.optimize_skills',
        'schedule': crontab(hour=2, minute=0),  # 2:00 AM daily
        'options': {'queue': 'low'}
    },
    
    # Daily gap detection (runs at 3:00 AM daily)
    'daily-gap-detection': {
        'task': 'ai_os.improvement.celery_tasks.detect_gaps',
        'schedule': crontab(hour=3, minute=0),  # 3:00 AM daily
        'options': {'queue': 'low'}
    },
    
    # Nightly knowledge update (runs at 4:00 AM daily)
    'nightly-knowledge-update': {
        'task': 'ai_os.improvement.celery_tasks.nightly_knowledge_update',
        'schedule': crontab(hour=4, minute=0),  # 4:00 AM daily
        'options': {'queue': 'low'}
    },
    
    # Hourly eval set building (for active skills - runs every 6 hours)
    'hourly-eval-set-building': {
        'task': 'ai_os.improvement.celery_tasks.build_eval_set',
        'schedule': crontab(minute=0, hour='*/6'),  # Every 6 hours
        'options': {'queue': 'low'},
        # Note: This would need to be modified to accept skill_name arguments
        # In a real implementation, we might have a separate task that
        # identifies active skills and builds eval sets for them
    },
}

# Configure timezone for beat scheduler
celery_app.conf.timezone = 'UTC'
