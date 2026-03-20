"""LangGraph setup and configuration."""

from langgraph.graph import StateGraph
from langgraph.checkpoint.redis import RedisSaver
from typing import Any

from .state import AgentState
from .nodes import ResearchAgentNodes, CodingAgentNodes, PlanningAgentNodes, TestingAgentNodes, DataAgentNodes
from .edges import TransitionConditions


class OrchestrationGraph:
    """Main orchestrator for agent workflows."""
    
    def __init__(self, redis_url: str):
        """Initialize the orchestration graph.
        
        Args:
            redis_url: Redis connection URL for checkpointing
        """
        self.redis_saver = RedisSaver(redis_url=redis_url)
        self.graphs: dict[str, StateGraph] = {}
        self._build_all_workflows()
    
    def _build_all_workflows(self):
        """Build workflows for all agent types."""
        self.graphs["research"] = self._build_research_workflow()
        self.graphs["coding"] = self._build_coding_workflow()
        self.graphs["planning"] = self._build_planning_workflow()
        self.graphs["testing"] = self._build_testing_workflow()
        self.graphs["data"] = self._build_data_workflow()
    
    def _build_research_workflow(self) -> StateGraph:
        """Build ResearchAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = ResearchAgentNodes()
        
        # Add nodes
        workflow.add_node("plan_research", nodes.plan_research)
        workflow.add_node("execute_searches", nodes.execute_searches)
        workflow.add_node("synthesize_findings", nodes.synthesize_findings)
        workflow.add_node("validate_output", nodes.validate_output)
        workflow.add_node("handle_error", nodes.handle_error)
        workflow.add_node("report_result", nodes.report_result)
        
        # Set entry point
        workflow.set_entry_point("plan_research")
        
        # Add edges
        workflow.add_edge("plan_research", "execute_searches")
        workflow.add_edge("execute_searches", "synthesize_findings")
        workflow.add_edge("synthesize_findings", "validate_output")
        
        # Conditional edges
        workflow.add_conditional_edges(
            "validate_output",
            TransitionConditions.is_valid_output,
            {
                "report_result": "report_result",
                "handle_error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "handle_error",
            TransitionConditions.should_retry_or_escalate,
            {
                "execute_searches": "execute_searches",
                "end": "__end__"
            }
        )
        
        workflow.add_edge("report_result", "__end__")
        
        return workflow
    
    def _build_coding_workflow(self) -> StateGraph:
        """Build CodingAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = CodingAgentNodes()
        
        # Add nodes
        workflow.add_node("understand_task", nodes.understand_task)
        workflow.add_node("research_codebase", nodes.research_codebase)
        workflow.add_node("write_code", nodes.write_code)
        workflow.add_node("run_tests", nodes.run_tests)
        workflow.add_node("analyze_failure", nodes.analyze_failure)
        workflow.add_node("fix_code", nodes.fix_code)
        workflow.add_node("commit", nodes.commit)
        workflow.add_node("report_result", nodes.report_result)
        workflow.add_node("handle_error", nodes.handle_error)
        
        # Set entry point
        workflow.set_entry_point("understand_task")
        
        # Add edges
        workflow.add_edge("understand_task", "research_codebase")
        workflow.add_edge("research_codebase", "write_code")
        workflow.add_edge("write_code", "run_tests")
        
        # Conditional edges from run_tests
        workflow.add_conditional_edges(
            "run_tests",
            TransitionConditions.should_commit_or_fix,
            {
                "commit": "commit",
                "analyze_failure": "analyze_failure",
                "handle_error": "handle_error"
            }
        )
        
        workflow.add_edge("analyze_failure", "fix_code")
        workflow.add_edge("fix_code", "run_tests")
        workflow.add_edge("commit", "report_result")
        workflow.add_edge("report_result", "__end__")
        workflow.add_edge("handle_error", "__end__")
        
        return workflow
    
    def _build_planning_workflow(self) -> StateGraph:
        """Build PlanningAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = PlanningAgentNodes()
        
        # Add nodes
        workflow.add_node("analyze_goal", nodes.analyze_goal)
        workflow.add_node("research_context", nodes.research_context)
        workflow.add_node("generate_strategy", nodes.generate_strategy)
        workflow.add_node("evaluate_strategy", nodes.evaluate_strategy)
        workflow.add_node("refine_strategy", nodes.refine_strategy)
        workflow.add_node("produce_plan", nodes.produce_plan)
        workflow.add_node("report_result", nodes.report_result)
        workflow.add_node("handle_error", nodes.handle_error)
        
        # Set entry point
        workflow.set_entry_point("analyze_goal")
        
        # Add edges
        workflow.add_edge("analyze_goal", "research_context")
        workflow.add_edge("research_context", "generate_strategy")
        workflow.add_edge("generate_strategy", "evaluate_strategy")
        
        # Conditional edges
        workflow.add_conditional_edges(
            "evaluate_strategy",
            TransitionConditions.is_strategy_good_enough,
            {
                "produce_plan": "produce_plan",
                "refine_strategy": "refine_strategy"
            }
        )
        
        workflow.add_edge("refine_strategy", "generate_strategy")
        workflow.add_edge("produce_plan", "report_result")
        workflow.add_edge("report_result", "__end__")
        workflow.add_edge("handle_error", "__end__")
        
        return workflow
    
    def _build_testing_workflow(self) -> StateGraph:
        """Build TestingAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = TestingAgentNodes()
        
        # Add nodes
        workflow.add_node("read_codebase", nodes.read_codebase)
        workflow.add_node("generate_test_cases", nodes.generate_test_cases)
        workflow.add_node("write_tests", nodes.write_tests)
        workflow.add_node("run_tests", nodes.run_tests)
        workflow.add_node("analyze_coverage", nodes.analyze_coverage)
        workflow.add_node("report_result", nodes.report_result)
        workflow.add_node("handle_error", nodes.handle_error)
        
        # Set entry point
        workflow.set_entry_point("read_codebase")
        
        # Add edges
        workflow.add_edge("read_codebase", "generate_test_cases")
        workflow.add_edge("generate_test_cases", "write_tests")
        workflow.add_edge("write_tests", "run_tests")
        workflow.add_edge("run_tests", "analyze_coverage")
        workflow.add_edge("analyze_coverage", "report_result")
        workflow.add_edge("report_result", "__end__")
        workflow.add_edge("handle_error", "__end__")
        
        return workflow
    
    def _build_data_workflow(self) -> StateGraph:
        """Build DataAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = DataAgentNodes()
        
        # Add nodes
        workflow.add_node("understand_schema", nodes.understand_schema)
        workflow.add_node("fetch_data", nodes.fetch_data)
        workflow.add_node("clean_data", nodes.clean_data)
        workflow.add_node("transform_data", nodes.transform_data)
        workflow.add_node("validate_output", nodes.validate_output)
        workflow.add_node("report_result", nodes.report_result)
        workflow.add_node("handle_error", nodes.handle_error)
        
        # Set entry point
        workflow.set_entry_point("understand_schema")
        
        # Add edges
        workflow.add_edge("understand_schema", "fetch_
