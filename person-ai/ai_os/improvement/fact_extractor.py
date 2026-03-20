"""Fact extractor for Phase 6 self-improvement.

Implements FactExtractor for extracting factual knowledge triples from execution traces.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
import structlog

from ai_os.core.model_router import ModelRouter, TaskType
from ai_os.skills.base import SkillResult

logger = structlog.get_logger()


@dataclass
class Fact:
    """Extracted factual knowledge triple."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    subject: str = ""  # Entity name
    predicate: str = ""  # Relation type
    object: str = ""  # Entity name or value
    subject_type: str = ""  # Type of subject (Person, Organization, Concept, etc.)
    object_type: str = ""  # Type of object
    confidence: float = 0.0  # Confidence score (0.0-1.0)
    source_type: str = ""  # Type of source (execution_trace, agent_output, etc.)
    source_id: str = ""  # ID of source (goal_id, agent_id, etc.)
    session_id: str = ""  # Session where fact was extracted
    extracted_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class FactExtractor:
    """Extracts factual knowledge triples from text using LLM."""
    
    def __init__(self, model_router: ModelRouter):
        """Initialize fact extractor.
        
        Args:
            model_router: Router for LLM calls
        """
        self.model_router = model_router
        self.logger = logger.bind(component="fact_extractor")
    
    async def extract(
        self, 
        text: str, 
        source_type: str, 
        source_id: str, 
        session_id: str
    ) -> List[Fact]:
        """Extract factual knowledge triples from text.
        
        Args:
            text: Text to extract facts from
            source_type: Type of source (execution_trace, agent_output, etc.)
            source_id: ID of source (goal_id, agent_id, etc.)
            session_id: Session ID
            
        Returns:
            List of Fact objects
        """
        if not text or not text.strip():
            return []
        
        self.logger.info(
            "Extracting facts from text",
            source_type=source_type,
            source_id=source_id,
            text_length=len(text)
        )
        
        # Create prompt for fact extraction
        prompt = self._create_fact_extraction_prompt(text)
        
        try:
            # Extract facts using model router
            response = await self.model_router.generate(
                TaskType.REASONING,
                prompt,
                max_tokens=1000,
                temperature=0.1  # Low temperature for consistent extraction
            )
            
            # Parse JSON response
            if hasattr(response, 'text'):
                response_text = response.text
            elif isinstance(response, dict) and 'text' in response:
                response_text = response['text']
            else:
                response_text = str(response)
            
            # Parse facts from JSON
            facts_data = json.loads(response_text)
            
            # Ensure it's a list
            if not isinstance(facts_data, list):
                facts_data = [facts_data] if isinstance(facts_data, dict) else []
            
            # Convert to Fact objects
            facts = []
            for fact_data in facts_data:
                fact = Fact(
                    subject=fact_data.get("subject", ""),
                    predicate=fact_data.get("predicate", ""),
                    object=fact_data.get("object", ""),
                    subject_type=fact_data.get("subject_type", ""),
                    object_type=fact_data.get("object_type", ""),
                    confidence=float(fact_data.get("confidence", 0.0)),
                    source_type=source_type,
                    source_id=source_id,
                    session_id=session_id,
                    metadata=fact_data.get("metadata", {})
                )
                # Only add facts with reasonable confidence
                if fact.confidence >= 0.3:  # Minimum confidence threshold
                    facts.append(fact)
            
            self.logger.info(
                "Fact extraction completed",
                source_id=source_id,
                facts_extracted=len(facts),
                total_candidates=len(facts_data)
            )
            
            return facts
            
        except json.JSONDecodeError as e:
            self.logger.error(
                "Failed to parse fact extraction response as JSON",
                error=str(e),
                source_id=source_id,
                response_text=response_text[:200] if 'response_text' in locals() else "N/A"
            )
            return []
        except Exception as e:
            self.logger.error(
                "Failed to extract facts",
                error=str(e),
                source_id=source_id,
                exc_info=True
            )
            return []
    
    def _create_fact_extraction_prompt(self, text: str) -> str:
        """Create prompt for LLM to extract factual knowledge triples.
        
        Args:
            text: Text to extract facts from
            
        Returns:
            Prompt string
        """
        return f"""
You are an expert knowledge engineer tasked with extracting factual knowledge triples from text.

TEXT TO ANALYZE:
{text}

INSTRUCTIONS:
1. Extract factual knowledge triples in the format: (subject, predicate, object)
2. For each triple, also provide:
   - subject_type: Type of subject (Person, Organization, Location, Concept, Event, etc.)
   - object_type: Type of object (same categories as subject_type, or Literal for values)
   - confidence: Your confidence in the accuracy of this triple (0.0-1.0)
   - metadata: Any additional relevant information as a JSON object
3. Only extract facts that are clearly stated or strongly implied in the text
4. Focus on objective, verifiable facts rather than opinions or speculation
5. Return ONLY a JSON array of fact objects, no additional text

EXAMPLE OUTPUT:
[
  {{
    "subject": "Albert Einstein",
    "predicate": "developed",
    "object": "Theory of Relativity",
    "subject_type": "Person",
    "object_type": "Concept",
    "confidence": 0.95,
    "metadata": {{"year": "1915", "field": "Physics"}}
  }},
  {{
    "subject": "Earth",
    "predicate": "orbits",
    "object": "Sun",
    "subject_type": "CelestialBody",
    "object_type": "CelestialBody",
    "confidence": 1.0,
    "metadata": {{"orbital_period_days": 365.25}}
  }}
]

Extract the facts now:
"""
    
    # In a real implementation, we would also have:
    # - A function to deduplicate facts based on subject-predicate-object
    # - A function to merge facts with different confidence scores
    # - Integration with the knowledge graph and vector memory systems


# Import uuid at the module level (needed for Fact dataclass)
import uuid
