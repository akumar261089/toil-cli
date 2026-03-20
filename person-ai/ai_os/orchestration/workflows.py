"""Predefined agent workflows for the orchestration system."""

from typing import Dict
from langgraph.graph import StateGraph, END
from .state import AgentState
from .nodes import ResearchAgentNodes, CodingAgentNodes, PlanningAgentNodes, TestingAgentNodes, DataAgentNodes
from .edges import TransitionConditions


class Workflows:
    """Predefined workflows for different agent types."""
    
    def __init__(self, tool_executor, model_router, skill_invoker):
        """Initialize workflows with required dependencies.
        
        Args:
            tool_executor: Tool executor instance
            model_router: Model router instance
            skill_invoker: Skill invoker instance
        """
        self.tool_executor = tool_executor
        self.model_router = model_router
        self.skill_invoker = skill_invoker
        self._workflows: Dict[str, StateGraph] = {}
        self._build_all_workflows()
    
    def _build_all_workflows(self):
        """Build workflows for all agent types."""
        self._workflows["research"] = self._build_research_workflow()
        self._workflows["coding"] = self._build_coding_workflow()
        self._workflows["planning"] = self._build_planning_workflow()
        self._workflows["testing"] = self._build_testing_workflow()
        self._workflows["data"] = self._build_data_workflow()
    
    def _build_research_workflow(self) -> StateGraph:
        """Build ResearchAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = ResearchAgentNodes(self.tool_executor, self.model_router, self.skill_invoker)
        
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
                END: END
            }
        )
        
        workflow.add_edge("report_result", END)
        
        return workflow
    
    def _build_coding_workflow(self) -> StateGraph:
        """Build CodingAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = CodingAgentNodes(self.tool_executor, self.model_router, self.skill_invoker)
        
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
        workflow.add_edge("report_result", END)
        workflow.add_edge("handle_error", END)
        
        return workflow
    
    def _build_planning_workflow(self) -> StateGraph:
        """Build PlanningAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = PlanningAgentNodes(self.tool_executor, self.model_router, self.skill_invoker)
        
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
        workflow.add_edge("report_result", END)
        workflow.add_edge("handle_error", END)
        
        return workflow
    
    def _build_testing_workflow(self) -> StateGraph:
        """Build TestingAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = TestingAgentNodes(self.tool_executor, self.model_router, self.skill_invoker)
        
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
        workflow.add_edge("report_result", END)
        workflow.add_edge("handle_error", END)
        
        return workflow
    
    def _build_data_workflow(self) -> StateGraph:
        """Build DataAgent workflow."""
        workflow = StateGraph(AgentState)
        nodes = DataAgentNodes(self.tool_executor, self.model_router, self.skill_invoker)
        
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
        workflow.add_edge("understand_schema", "fetch_data")
        workflow.add_edge("fetch_data", "clean_data")
        workflow.add_edge("clean_data", "transform_data")
        workflow.add_edge("transform_data", "validate_output")
        
        # Conditional edges
        workflow.add_conditional_edges(
            "validate_output",
            TransitionConditions.is_valid_output,
            {
                "report_result": "report_result",
                "handle_error": "handle_error"
            }
        )
        
        workflow.add_edge("report_result", END)
        workflow.add_edge("handle_error", END)
        
        return workflow
    
    def get_workflow(self, agent_type: str) -> StateGraph:
        """Get a workflow by agent type.
        
        Args:
            agent_type: Type of agent (research, coding, planning, testing, data)
            
        Returns:
            StateGraph for the specified agent type
            
        Raises:
            ValueError: If agent type is not supported
        """
        if agent_type not in self._workflows:
            raise ValueError(f"Unsupported agent type: {agent_type}")
        return self._workflows[agent_type]
    
    def list_workflows(self) -> list[str]:
        """List all available workflow types.
        
        Returns:
            List of workflow type strings
        """
        return list(self._workflows.keys())