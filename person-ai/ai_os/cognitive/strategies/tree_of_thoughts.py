"""Tree of Thoughts (ToT) reasoning strategy.

Implements branching exploration of reasoning paths with pruning
based on confidence scores. Explores multiple approaches in parallel
and selects the most promising path.
"""

import heapq
from dataclasses import dataclass, field
from typing import Optional

import structlog

from ai_os.cognitive.strategies.base import (
    ReasoningStrategy,
    ReasoningRequest,
    ReasoningTrace,
    ThoughtStep,
    ThoughtType,
)
from ai_os.models.router import ModelRouter

logger = structlog.get_logger()


@dataclass
class ThoughtNode:
    """A node in the thought tree.

    Attributes:
        content: The thought content
        confidence: Confidence score for this thought
        depth: Depth in the tree (0 = root)
        parent: Parent node (None for root)
        children: Child nodes
        visited: Whether this node has been expanded
    """
    content: str
    confidence: float
    depth: int = 0
    parent: Optional["ThoughtNode"] = None
    children: list["ThoughtNode"] = field(default_factory=list)
    visited: bool = False

    @property
    def path_confidence(self) -> float:
        """Calculate cumulative confidence along path to root."""
        if self.parent is None:
            return self.confidence
        return (self.confidence + self.parent.path_confidence) / 2

    def get_path(self) -> list["ThoughtNode"]:
        """Get the path from root to this node."""
        path = []
        current: Optional[ThoughtNode] = self
        while current:
            path.append(current)
            current = current.parent
        return list(reversed(path))


class TreeOfThoughtsStrategy(ReasoningStrategy):
    """Tree of Thoughts reasoning strategy.

    Explores multiple reasoning paths in parallel, evaluating each
    path's quality and pruning low-confidence branches. Best for
    problems with multiple possible approaches.

    Example:
        Root: How to solve X?
        ├── Branch A: Approach via method 1 (confidence: 0.7)
        │   ├── Step A1: Do this (confidence: 0.8)
        │   └── Step A2: Then that (confidence: 0.6)
        ├── Branch B: Approach via method 2 (confidence: 0.8) ← Selected
        │   ├── Step B1: Do this (confidence: 0.9)
        │   └── Step B2: Then that (confidence: 0.85)
        └── Branch C: Approach via method 3 (pruned - confidence: 0.4)
    """

    def __init__(
        self,
        model_router: ModelRouter,
        max_branches: int = 3,
        max_depth: int = 4,
        pruning_threshold: float = 0.4,
        beam_width: int = 2
    ):
        """Initialize ToT strategy.

        Args:
            model_router: Model router for LLM calls
            max_branches: Maximum branches to explore at each level
            max_depth: Maximum depth of the tree
            pruning_threshold: Minimum confidence to keep a branch
            beam_width: Number of top branches to keep at each level
        """
        super().__init__(model_router)
        self.max_branches = max_branches
        self.max_depth = max_depth
        self.pruning_threshold = pruning_threshold
        self.beam_width = beam_width
        self.logger = logger.bind(strategy="tree_of_thoughts")

    @property
    def strategy_type(self) -> str:
        """Return the strategy type."""
        return "tree_of_thoughts"

    async def execute(self, request: ReasoningRequest) -> ReasoningTrace:
        """Execute Tree of Thoughts reasoning.

        Args:
            request: Reasoning request

        Returns:
            Complete reasoning trace with best path
        """
        trace = self._create_trace(request)
        self.logger.info(
            "Starting ToT reasoning",
            query=request.query[:100],
            max_branches=self.max_branches,
            max_depth=self.max_depth
        )

        try:
            # Initialize root
            root = ThoughtNode(
                content=f"Problem: {request.query}",
                confidence=1.0,
                depth=0
            )

            # Build tree level by level
            current_level = [root]
            iteration = 0
            max_iterations = min(3, request.max_steps // 2)  # Limit iterations

            while current_level and iteration < max_iterations:
                iteration += 1
                self.logger.debug(
                    f"ToT iteration {iteration}",
                    nodes=len(current_level)
                )

                # Expand each node at current level
                next_level = []
                for node in current_level:
                    if node.depth >= self.max_depth:
                        continue

                    # Generate branches for this node
                    branches = await self._generate_branches(
                        node, request, self.max_branches
                    )

                    # Evaluate and filter branches
                    evaluated = await self._evaluate_branches(branches, request)

                    # Prune low-confidence branches
                    kept = self._prune_branches(evaluated)

                    # Add to tree
                    for branch in kept:
                        branch.parent = node
                        node.children.append(branch)
                        next_level.append(branch)

                # Keep only top beam_width branches
                current_level = self._select_beam(next_level)

                # Add steps to trace for this level
                for i, node in enumerate(current_level, 1):
                    step = ThoughtStep(
                        step_number=len(trace.steps) + 1,
                        thought_type=ThoughtType.REASONING,
                        content=f"Branch {i}: {node.content}",
                        confidence=node.confidence,
                        metadata={
                            "depth": node.depth,
                            "path_confidence": node.path_confidence
                        }
                    )
                    trace.add_step(step)

            # Find best path
            best_leaf = self._find_best_leaf(root)
            best_path = best_leaf.get_path() if best_leaf else [root]

            # Generate final answer from best path
            final_answer = await self._synthesize_answer(best_path, request)
            final_confidence = best_leaf.path_confidence if best_leaf else 0.5

            trace.complete(final_answer, final_confidence)

            self.logger.info(
                "ToT reasoning complete",
                iterations=iteration,
                final_confidence=final_confidence,
                total_steps=len(trace.steps)
            )

        except Exception as e:
            self.logger.error("ToT reasoning failed", error=str(e))
            trace.add_step(ThoughtStep(
                step_number=len(trace.steps) + 1,
                thought_type=ThoughtType.CONCLUSION,
                content=f"Error: {str(e)}",
                confidence=0.0
            ))
            trace.complete("Error: Reasoning failed", 0.0)

        return trace

    async def _generate_branches(
        self,
        node: ThoughtNode,
        request: ReasoningRequest,
        num_branches: int
    ) -> list[ThoughtNode]:
        """Generate possible next steps from a node.

        Args:
            node: Current node
            request: Original request
            num_branches: Number of branches to generate

        Returns:
            List of new thought nodes
        """
        # Build context from path
        path = node.get_path()
        context = "\n".join(f"Step {i+1}: {n.content}"
                           for i, n in enumerate(path))

        prompt = f"""Given the following reasoning path:

{context}

Generate {num_branches} different possible next steps or approaches to solve:
{request.query}

Each approach should be distinct and creative. Format as:
Approach 1: [description]
Approach 2: [description]
..."""

        try:
            response = await self._call_llm(
                prompt=prompt,
                max_tokens=800,
                temperature=0.8  # Higher for creativity
            )

            # Parse approaches
            branches = []
            import re
            matches = re.findall(
                r'Approach\s*\d+[:\s]+(.+?)(?=Approach|\Z)',
                response,
                re.DOTALL | re.IGNORECASE
            )

            for content in matches[:num_branches]:
                content = content.strip()
                if content:
                    # Initial confidence based on length and clarity
                    confidence = self._initial_confidence(content)
                    branches.append(ThoughtNode(
                        content=content,
                        confidence=confidence,
                        depth=node.depth + 1
                    ))

            return branches

        except Exception as e:
            self.logger.error("Failed to generate branches", error=str(e))
            return []

    async def _evaluate_branches(
        self,
        branches: list[ThoughtNode],
        request: ReasoningRequest
    ) -> list[ThoughtNode]:
        """Evaluate and score each branch.

        Args:
            branches: List of branches to evaluate
            request: Original request

        Returns:
            Branches with updated confidence scores
        """
        if not branches:
            return []

        evaluated = []
        for branch in branches:
            prompt = f"""Rate the quality of this approach (0-10):

Problem: {request.query}
Approach: {branch.content}

Respond with just a number 0-10."""

            try:
                response = await self._call_llm(
                    prompt=prompt,
                    max_tokens=10,
                    temperature=0.1
                )

                # Extract score
                import re
                match = re.search(r'(\d+\.?\d*)', response)
                if match:
                    score = float(match.group(1))
                    branch.confidence = min(max(score / 10, 0.0), 1.0)
                else:
                    branch.confidence = 0.5

            except Exception as e:
                self.logger.warning(f"Failed to evaluate branch: {e}")
                branch.confidence = 0.5

            evaluated.append(branch)

        return evaluated

    def _prune_branches(self, branches: list[ThoughtNode]) -> list[ThoughtNode]:
        """Remove low-confidence branches.

        Args:
            branches: List of branches

        Returns:
            Filtered list of branches
        """
        kept = [b for b in branches if b.confidence >= self.pruning_threshold]
        pruned = len(branches) - len(kept)

        if pruned > 0:
            self.logger.debug(f"Pruned {pruned} low-confidence branches")

        return kept

    def _select_beam(self, branches: list[ThoughtNode]) -> list[ThoughtNode]:
        """Select top branches using beam search.

        Args:
            branches: List of branches

        Returns:
            Top beam_width branches
        """
        # Sort by path confidence
        sorted_branches = sorted(
            branches,
            key=lambda b: b.path_confidence,
            reverse=True
        )
        return sorted_branches[:self.beam_width]

    def _find_best_leaf(self, root: ThoughtNode) -> Optional[ThoughtNode]:
        """Find the best leaf node in the tree.

        Args:
            root: Root of the tree

        Returns:
            Best leaf node or None
        """
        best: Optional[ThoughtNode] = None
        best_score = 0.0

        def traverse(node: ThoughtNode):
            nonlocal best, best_score

            if not node.children:  # Leaf node
                score = node.path_confidence
                if score > best_score:
                    best_score = score
                    best = node
            else:
                for child in node.children:
                    traverse(child)

        traverse(root)
        return best

    async def _synthesize_answer(
        self,
        path: list[ThoughtNode],
        request: ReasoningRequest
    ) -> str:
        """Synthesize final answer from best path.

        Args:
            path: Best reasoning path
            request: Original request

        Returns:
            Final answer string
        """
        if not path:
            return "No solution found"

        # Build reasoning summary
        reasoning = "\n".join(
            f"Step {i+1}: {node.content}"
            for i, node in enumerate(path[1:])  # Skip root
        )

        prompt = f"""Based on this reasoning:

{reasoning}

Provide a clear, concise final answer to:
{request.query}

Final Answer:"""

        try:
            response = await self._call_llm(
                prompt=prompt,
                max_tokens=500,
                temperature=0.3
            )
            return response.strip()
        except Exception as e:
            self.logger.error("Failed to synthesize answer", error=str(e))
            return path[-1].content if path else "Error generating answer"

    def _initial_confidence(self, content: str) -> float:
        """Calculate initial confidence based on content heuristics.

        Args:
            content: Thought content

        Returns:
            Initial confidence score
        """
        confidence = 0.5

        # Longer content often indicates more thought
        if len(content) > 50:
            confidence += 0.1

        # Content with specific details
        if any(word in content.lower() for word in ['because', 'since', 'therefore']):
            confidence += 0.1

        # Content with numbers or specifics
        import re
        if re.search(r'\d+', content):
            confidence += 0.05

        return min(confidence, 0.9)  # Cap at 0.9 for initial
