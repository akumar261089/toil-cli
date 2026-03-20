"""ResearchAgent implementation for information gathering and synthesis.

This agent specializes in:
- Web search and content extraction
- Document analysis and summarization
- Multi-source information synthesis
- Fact verification
- Research report generation
"""

from __future__ import annotations

import json
from typing import Any, Optional
from datetime import datetime

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentState
from ai_os.skills.registry import SkillInvoker

logger = structlog.get_logger()


class ResearchAgent(Agent):
    """Agent for research tasks and information synthesis.

    Capabilities:
    - Web search and content extraction
    - Document analysis and summarization
    - Multi-source information synthesis
    - Fact verification
    - Research report generation

    State Machine:
    IDLE → RECEIVE_GOAL → PLAN_RESEARCH → EXECUTE_SEARCH → SYNTHESIZE → REPORT → IDLE
    """

    def __init__(
        self,
        config: AgentConfig,
        context: Optional[AgentContext] = None,
    ):
        """Initialize ResearchAgent.

        Args:
            config: Agent configuration
            context: Optional runtime context
        """
        super().__init__(config, context)
        self._skill_invoker = SkillInvoker()
        self._research_state: dict[str, Any] = {
            "goal": None,
            "search_queries": [],
            "sources": [],
            "findings": [],
            "synthesis": None,
            "report": None,
        }
        self._log = logger.bind(
            component="research_agent",
            agent_id=self.agent_id,
            agent_type="research"
        )

    async def initialize(self) -> None:
        """Initialize the research agent.

        Sets up skill invoker and loads any necessary resources.
        """
        self._log.info("research_agent_initializing")

        # Initialize skill invoker with research-specific skills
        await self._skill_invoker.initialize()

        self._log.info("research_agent_initialized")

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Execute a research task.

        Args:
            task: Task specification containing:
                - goal: Research goal/question
                - context: Additional context
                - max_sources: Maximum sources to gather (default 10)
                - output_format: Report format (default "structured")

        Returns:
            Research result with findings and report
        """
        goal = task.get("goal", "")
        context = task.get("context", {})
        max_sources = task.get("max_sources", 10)
        output_format = task.get("output_format", "structured")

        self._log.info(
            "research_task_started",
            goal=goal,
            max_sources=max_sources
        )

        try:
            # Step 1: Plan research
            self._research_state["goal"] = goal
            search_queries = await self._plan_research(goal, context)
            self._research_state["search_queries"] = search_queries

            # Step 2: Execute searches
            sources = []
            for query in search_queries[:max_sources]:
                search_results = await self._execute_search(query)
                sources.extend(search_results)
            self._research_state["sources"] = sources

            # Step 3: Analyze sources
            findings = await self._analyze_sources(sources, goal)
            self._research_state["findings"] = findings

            # Step 4: Synthesize findings
            synthesis = await self._synthesize_findings(findings, goal)
            self._research_state["synthesis"] = synthesis

            # Step 5: Generate report
            report = await self._generate_report(synthesis, output_format)
            self._research_state["report"] = report

            self._log.info(
                "research_task_completed",
                sources_count=len(sources),
                findings_count=len(findings)
            )

            return {
                "status": "success",
                "goal": goal,
                "sources": sources,
                "findings": findings,
                "synthesis": synthesis,
                "report": report,
                "metadata": {
                    "sources_count": len(sources),
                    "findings_count": len(findings),
                    "completed_at": datetime.utcnow().isoformat(),
                }
            }

        except Exception as e:
            self._log.error("research_task_failed", error=str(e))
            return {
                "status": "error",
                "goal": goal,
                "error": str(e),
                "partial_results": self._research_state
            }

    async def _plan_research(
        self,
        goal: str,
        context: dict[str, Any]
    ) -> list[str]:
        """Plan research by generating search queries.

        Args:
            goal: Research goal
            context: Additional context

        Returns:
            List of search queries
        """
        self._log.debug("planning_research", goal=goal)

        # Use skill invoker to generate search queries
        # In a real implementation, this would use an LLM
        queries = [
            f"{goal} overview",
            f"{goal} key concepts",
            f"{goal} best practices",
            f"{goal} examples",
        ]

        # Add context-specific queries
        if context.get("domain"):
            queries.append(f"{goal} {context['domain']}")

        self._log.debug("research_plan_created", queries=queries)
        return queries

    async def _execute_search(self, query: str) -> list[dict[str, Any]]:
        """Execute a web search.

        Args:
            query: Search query

        Returns:
            List of search results
        """
        self._log.debug("executing_search", query=query)

        try:
            # Invoke web_search skill
            result = await self._skill_invoker.invoke(
                skill_id="web_search",
                parameters={"query": query, "max_results": 5},
                agent_id=self.agent_id
            )

            sources = result.get("results", [])
            self._log.debug("search_completed", query=query, results=len(sources))
            return sources

        except Exception as e:
            self._log.warning("search_failed", query=query, error=str(e))
            return []

    async def _analyze_sources(
        self,
        sources: list[dict[str, Any]],
        goal: str
    ) -> list[dict[str, Any]]:
        """Analyze sources for relevance and extract key findings.

        Args:
            sources: List of sources
            goal: Research goal

        Returns:
            List of findings
        """
        self._log.debug("analyzing_sources", sources_count=len(sources))

        findings = []
        for source in sources:
            try:
                # Extract key information from source
                finding = {
                    "source_url": source.get("url", "unknown"),
                    "source_title": source.get("title", "Untitled"),
                    "relevance_score": self._calculate_relevance(source, goal),
                    "key_points": source.get("snippet", "").split(". ")[:3],
                    "extracted_at": datetime.utcnow().isoformat(),
                }
                findings.append(finding)
            except Exception as e:
                self._log.warning("source_analysis_failed", error=str(e))

        # Sort by relevance
        findings.sort(key=lambda x: x["relevance_score"], reverse=True)

        self._log.debug("analysis_completed", findings_count=len(findings))
        return findings

    def _calculate_relevance(self, source: dict[str, Any], goal: str) -> float:
        """Calculate relevance score for a source.

        Args:
            source: Source data
            goal: Research goal

        Returns:
            Relevance score (0-1)
        """
        # Simple relevance calculation based on keyword matching
        # In production, this would use embeddings or LLM scoring
        goal_words = set(goal.lower().split())
        content = f"{source.get('title', '')} {source.get('snippet', '')}".lower()
        content_words = set(content.split())

        if not goal_words:
            return 0.5

        overlap = len(goal_words & content_words)
        return min(overlap / len(goal_words) * 1.5, 1.0)

    async def _synthesize_findings(
        self,
        findings: list[dict[str, Any]],
        goal: str
    ) -> dict[str, Any]:
        """Synthesize findings into coherent understanding.

        Args:
            findings: List of findings
            goal: Research goal

        Returns:
            Synthesis result
        """
        self._log.debug("synthesizing_findings", findings_count=len(findings))

        # Group findings by theme
        themes = {}
        for finding in findings:
            for point in finding.get("key_points", []):
                # Simple theme extraction (first few words)
                theme = " ".join(point.split()[:3]) if point else "general"
                if theme not in themes:
                    themes[theme] = []
                themes[theme].append({
                    "point": point,
                    "source": finding["source_title"],
                    "relevance": finding["relevance_score"]
                })

        synthesis = {
            "goal": goal,
            "summary": f"Research on '{goal}' found {len(findings)} relevant sources "
                      f"covering {len(themes)} key themes.",
            "themes": themes,
            "key_insights": [
                f"Found {len(findings)} relevant sources"
            ],
            "confidence_score": min(len(findings) / 10, 1.0),
            "synthesized_at": datetime.utcnow().isoformat(),
        }

        self._log.debug("synthesis_completed")
        return synthesis

    async def _generate_report(
        self,
        synthesis: dict[str, Any],
        output_format: str
    ) -> dict[str, Any]:
        """Generate research report.

        Args:
            synthesis: Synthesis result
            output_format: Report format

        Returns:
            Generated report
        """
        self._log.debug("generating_report", format=output_format)

        if output_format == "structured":
            report = {
                "title": f"Research Report: {synthesis['goal']}",
                "executive_summary": synthesis["summary"],
                "key_findings": synthesis["key_insights"],
                "detailed_analysis": synthesis["themes"],
                "confidence": synthesis["confidence_score"],
                "generated_at": datetime.utcnow().isoformat(),
            }
        elif output_format == "markdown":
            report = {
                "format": "markdown",
                "content": self._format_markdown_report(synthesis)
            }
        else:
            report = {"format": "json", "content": synthesis}

        self._log.debug("report_generated")
        return report

    def _format_markdown_report(self, synthesis: dict[str, Any]) -> str:
        """Format synthesis as markdown report.

        Args:
            synthesis: Synthesis result

        Returns:
            Markdown formatted report
        """
        lines = [
            f"# Research Report: {synthesis['goal']}",
            "",
            "## Executive Summary",
            synthesis["summary"],
            "",
            "## Key Findings",
        ]

        for insight in synthesis["key_insights"]:
            lines.append(f"- {insight}")

        lines.extend(["", "## Detailed Analysis", ""])

        for theme, points in synthesis["themes"].items():
            lines.append(f"### {theme}")
            for point_data in points[:3]:  # Limit points per theme
                lines.append(f"- {point_data['point']}")
            lines.append("")

        lines.extend([
            "## Confidence Assessment",
            f"Confidence Score: {synthesis['confidence_score']:.2%}",
            "",
            f"*Report generated at {synthesis['synthesized_at']}*"
        ])

        return "\n".join(lines)

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._log.info("research_agent_cleaning_up")

        # Clean up skill invoker
        await self._skill_invoker.cleanup()

        # Clear research state
        self._research_state.clear()

        self._log.info("research_agent_cleaned_up")

    def to_dict(self) -> dict[str, Any]:
        """Convert agent to dictionary representation."""
        base_dict = super().to_dict()
        base_dict["research_state"] = self._research_state
        return base_dict
