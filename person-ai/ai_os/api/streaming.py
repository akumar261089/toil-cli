"""SSE streaming router."""

import asyncio
import json
from typing import AsyncIterator, Dict, Optional

from fastapi import Request
from fastapi.responses import StreamingResponse

import structlog

from ai_os.core.context import get_current_context

logger = structlog.get_logger()


class StreamRouter:
    """Handles Server-Sent Events streaming."""
    
    def __init__(self):
        # In a real implementation, this would use Redis or similar for pub/sub
        self.streams: Dict[str, asyncio.Queue] = {}
    
    async def create_stream(self, stream_id: str) -> asyncio.Queue:
        """Create a new stream."""
        if stream_id not in self.streams:
            self.streams[stream_id] = asyncio.Queue()
        return self.streams[stream_id]
    
    async def send_event(self, stream_id: str, event_type: str, data: dict):
        """Send an event to a stream."""
        if stream_id in self.streams:
            await self.streams[stream_id].put({
                "type": event_type,
                "data": data
            })
    
    async def event_generator(self, request: Request, stream_id: str) -> AsyncIterator[str]:
        """Generate SSE events."""
        queue = await self.create_stream(stream_id)
        
        try:
            while True:
                # Check if client disconnected
                if await request.is_disconnected():
                    break
                
                try:
                    # Wait for event with timeout to allow disconnection check
                    event = await asyncio.wait_for(queue.get(), timeout=1.0)
                    yield f"event: {event['type']}\ndata: {json.dumps(event['data'])}\n\n"
                except asyncio.TimeoutError:
                    # Continue loop to check for disconnection
                    continue
                except Exception as e:
                    logger.error("Error in event generator", error=str(e))
                    break
        finally:
            # Cleanup
            if stream_id in self.streams:
                del self.streams[stream_id]
    
    def get_stream_response(self, request: Request, stream_id: str) -> StreamingResponse:
        """Get a StreamingResponse for SSE."""
        return StreamingResponse(
            self.event_generator(request, stream_id),
            media_type="text/event-stream"
        )