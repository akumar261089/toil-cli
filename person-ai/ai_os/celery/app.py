"""Celery application configuration for AI OS.

Configures Celery with Redis broker and result backend,
defines task routing for priority queues.
"""

from __future__ import annotations

import os
from celery import Celery
from kombu import Queue

from ai_os.config import settings


def create_celery_app() -> Celery:
    """Create and configure Celery application.
    
    Returns:
        Configured Celery instance
    """
    # Get Redis URL from settings
    redis_url = getattr(settings, 'redis_url', 'redis://localhost:6379/0')
    
    # Create Celery instance
    app = Celery(
        'ai_os',
        broker=redis_url,
        backend=redis_url,
        include=[
            'ai_os.celery.tasks',
            'ai_os.improvement.celery_tasks'
        ]
    )
    
    # Configure Celery
    app.conf.update(
        # Task serialization
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        
        # Task routing
        task_routes={
            'ai_os.celery.tasks.execute_agent': {'queue': 'normal'},
            'ai_os.celery.tasks.run_skill': {'queue': 'normal'},
            'ai_os.celery.tasks.call_tool': {'queue': 'normal'},
            'ai_os.improvement.celery_tasks.optimize_skills': {'queue': 'low'},
            'ai_os.improvement.celery_tasks.detect_gaps': {'queue': 'low'},
            'ai_os.improvement.celery_tasks.nightly_knowledge_update': {'queue': 'low'},
        },
        
        # Define queues
        task_queues=(
            Queue('high', routing_key='high.#'),
            Queue('normal', routing_key='normal.#'),
            Queue('low', routing_key='low.#'),
        ),
        
        # Default queue
        task_default_queue='normal',
        task_default_exchange='tasks',
        task_default_exchange_type='topic',
        task_default_routing_key='normal.default',
        
        # Worker configuration
        worker_prefetch_multiplier=1,
        task_acks_late=True,
        
        # Result expiration
        result_expires=3600,  # 1 hour
        
        # Task execution
        task_always_eager=False,  # Set to True for testing
        task_eager_propagates=True,
    )
    
    # Auto-discover tasks
    app.autodiscover_tasks(['ai_os.celery', 'ai_os.improvement'])
    
    return app


# Create the app instance
celery_app = create_celery_app()


if __name__ == '__main__':
    celery_app.start()
