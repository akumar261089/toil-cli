"""DataAgent implementation for data processing, analysis, and transformation.

This agent specializes in:
- Data loading from various sources
- Data cleaning and validation
- Data transformation
- Statistical analysis
- Visualization generation
"""

from __future__ import annotations

import json
from typing import Any, Optional
from datetime import datetime
from enum import Enum, auto

import structlog

from ai_os.agents.base import Agent, AgentConfig, AgentContext, AgentState
from ai_os.skills.registry import SkillInvoker

logger = structlog.get_logger()


class DataSourceType(Enum):
    """Supported data source types."""
    FILE = "file"
    DATABASE = "database"
    API = "api"
    STREAM = "stream"


class DataOperation(Enum):
    """Data operations available."""
    LOAD = auto()
    CLEAN = auto()
    TRANSFORM = auto()
    ANALYZE = auto()
    EXPORT = auto()


class DataAgent(Agent):
    """Agent for data processing and analysis tasks.

    Capabilities:
    - Data loading from various sources
    - Data cleaning and validation
    - Data transformation
    - Statistical analysis
    - Visualization generation

    State Machine:
    IDLE → RECEIVE_DATA_SPEC → LOAD → VALIDATE → TRANSFORM → ANALYZE → EXPORT → IDLE
    """

    def __init__(
        self,
        config: AgentConfig,
        context: Optional[AgentContext] = None,
    ):
        """Initialize DataAgent.

        Args:
            config: Agent configuration
            context: Optional runtime context
        """
        super().__init__(config, context)
        self._skill_invoker = SkillInvoker()
        self._data_state: dict[str, Any] = {
            "data_spec": None,
            "raw_data": None,
            "validation_results": None,
            "cleaned_data": None,
            "transformed_data": None,
            "analysis_results": None,
            "export_results": None,
        }
        self._log = logger.bind(
            component="data_agent",
            agent_id=self.agent_id,
            agent_type="data"
        )

    async def initialize(self) -> None:
        """Initialize the data agent."""
        self._log.info("data_agent_initializing")
        await self._skill_invoker.initialize()
        self._log.info("data_agent_initialized")

    async def execute(self, task: dict[str, Any]) -> dict[str, Any]:
        """Execute a data processing task.

        Args:
            task: Task specification containing:
                - operation: Data operation (load, clean, transform, analyze, export)
                - source: Data source specification
                - transformations: List of transformations to apply
                - analysis: Analysis configuration
                - output: Output configuration
                - context: Additional context

        Returns:
            Data processing result
        """
        operation_str = task.get("operation", "load")
        source = task.get("source", {})
        transformations = task.get("transformations", [])
        analysis_config = task.get("analysis", {})
        output_config = task.get("output", {})
        context = task.get("context", {})

        self._log.info(
            "data_task_started",
            operation=operation_str,
            source_type=source.get("type", "unknown")
        )

        try:
            # Parse operation
            operation = self._parse_operation(operation_str)
            self._data_state["data_spec"] = task

            result = {}

            # Step 1: Load data (if needed)
            if operation in {DataOperation.LOAD, DataOperation.CLEAN, DataOperation.TRANSFORM, DataOperation.ANALYZE}:
                raw_data = await self._load_data(source)
                self._data_state["raw_data"] = raw_data
                result["loaded"] = {
                    "rows": len(raw_data) if isinstance(raw_data, list) else 0,
                    "columns": len(raw_data[0]) if isinstance(raw_data, list) and raw_data else 0,
                }

            # Step 2: Validate data
            if self._data_state["raw_data"]:
                validation_results = await self._validate_data(self._data_state["raw_data"])
                self._data_state["validation_results"] = validation_results
                result["validation"] = validation_results

            # Step 3: Clean data
            if operation in {DataOperation.CLEAN, DataOperation.TRANSFORM, DataOperation.ANALYZE}:
                cleaned_data = await self._clean_data(self._data_state["raw_data"])
                self._data_state["cleaned_data"] = cleaned_data
                result["cleaned"] = {
                    "rows": len(cleaned_data) if isinstance(cleaned_data, list) else 0,
                }

            # Step 4: Transform data
            if operation in {DataOperation.TRANSFORM, DataOperation.ANALYZE} and transformations:
                transformed_data = await self._transform_data(
                    self._data_state.get("cleaned_data") or self._data_state["raw_data"],
                    transformations
                )
                self._data_state["transformed_data"] = transformed_data
                result["transformed"] = {
                    "rows": len(transformed_data) if isinstance(transformed_data, list) else 0,
                    "transformations_applied": len(transformations),
                }

            # Step 5: Analyze data
            if operation == DataOperation.ANALYZE:
                data_to_analyze = (
                    self._data_state.get("transformed_data") or
                    self._data_state.get("cleaned_data") or
                    self._data_state["raw_data"]
                )
                analysis_results = await self._analyze_data(data_to_analyze, analysis_config)
                self._data_state["analysis_results"] = analysis_results
                result["analysis"] = analysis_results

            # Step 6: Export data
            if operation == DataOperation.EXPORT or output_config:
                data_to_export = (
                    self._data_state.get("transformed_data") or
                    self._data_state.get("cleaned_data") or
                    self._data_state["raw_data"]
                )
                export_results = await self._export_data(data_to_export, output_config)
                self._data_state["export_results"] = export_results
                result["export"] = export_results

            self._log.info(
                "data_task_completed",
                operation=operation_str,
                rows_processed=result.get("loaded", {}).get("rows", 0)
            )

            return {
                "status": "success",
                "operation": operation_str,
                "results": result,
                "metadata": {
                    "rows_processed": result.get("loaded", {}).get("rows", 0),
                    "columns": result.get("loaded", {}).get("columns", 0),
                    "completed_at": datetime.utcnow().isoformat(),
                }
            }

        except Exception as e:
            self._log.error("data_task_failed", error=str(e))
            return {
                "status": "error",
                "operation": operation_str,
                "error": str(e),
                "partial_results": self._data_state
            }

    def _parse_operation(self, operation_str: str) -> DataOperation:
        """Parse operation string to enum."""
        mapping = {
            "load": DataOperation.LOAD,
            "clean": DataOperation.CLEAN,
            "transform": DataOperation.TRANSFORM,
            "analyze": DataOperation.ANALYZE,
            "export": DataOperation.EXPORT,
        }
        return mapping.get(operation_str.lower(), DataOperation.LOAD)

    async def _load_data(self, source: dict[str, Any]) -> Any:
        """Load data from source.

        Args:
            source: Data source specification

        Returns:
            Loaded data
        """
        self._log.debug("loading_data", source_type=source.get("type"))

        source_type = source.get("type", "file")

        if source_type == "file":
            # Load from file
            result = await self._skill_invoker.invoke(
                skill_id="data_load",
                parameters={
                    "source_type": "file",
                    "path": source.get("path"),
                    "format": source.get("format", "auto"),
                },
                agent_id=self.agent_id
            )
            return result.get("data", [])

        elif source_type == "database":
            # Load from database
            result = await self._skill_invoker.invoke(
                skill_id="data_load",
                parameters={
                    "source_type": "database",
                    "connection_string": source.get("connection_string"),
                    "query": source.get("query"),
                },
                agent_id=self.agent_id
            )
            return result.get("data", [])

        elif source_type == "api":
            # Load from API
            result = await self._skill_invoker.invoke(
                skill_id="data_load",
                parameters={
                    "source_type": "api",
                    "url": source.get("url"),
                    "method": source.get("method", "GET"),
                    "headers": source.get("headers", {}),
                },
                agent_id=self.agent_id
            )
            return result.get("data", [])

        else:
            raise ValueError(f"Unknown source type: {source_type}")

    async def _validate_data(self, data: Any) -> dict[str, Any]:
        """Validate data quality.

        Args:
            data: Data to validate

        Returns:
            Validation results
        """
        self._log.debug("validating_data")

        if not isinstance(data, list):
            return {"valid": False, "error": "Data must be a list of records"}

        if not data:
            return {"valid": True, "warnings": ["Empty dataset"]}

        # Check for common issues
        issues = []
        warnings = []

        # Check for null values
        null_counts = {}
        if data and isinstance(data[0], dict):
            for record in data:
                for key, value in record.items():
                    if value is None or value == "":
                        null_counts[key] = null_counts.get(key, 0) + 1

        if null_counts:
            warnings.append(f"Found null values in columns: {list(null_counts.keys())}")

        # Check for duplicates
        if data:
            unique_count = len(set(json.dumps(r, sort_keys=True) for r in data if isinstance(r, dict)))
            if unique_count < len(data):
                duplicate_count = len(data) - unique_count
                warnings.append(f"Found {duplicate_count} duplicate records")

        # Check data types consistency
        if data and isinstance(data[0], dict):
            type_map = {}
            for key in data[0].keys():
                types = set(type(r.get(key)).__name__ for r in data if r.get(key) is not None)
                if len(types) > 1:
                    type_map[key] = list(types)

            if type_map:
                warnings.append(f"Inconsistent data types: {type_map}")

        return {
            "valid": len(issues) == 0,
            "record_count": len(data),
            "column_count": len(data[0]) if data and isinstance(data[0], dict) else 0,
            "issues": issues,
            "warnings": warnings,
            "null_counts": null_counts,
        }

    async def _clean_data(self, data: Any) -> Any:
        """Clean data by handling missing values and outliers.

        Args:
            data: Data to clean

        Returns:
            Cleaned data
        """
        self._log.debug("cleaning_data")

        if not isinstance(data, list):
            return data

        cleaned = []

        for record in data:
            if not isinstance(record, dict):
                cleaned.append(record)
                continue

            cleaned_record = {}
            for key, value in record.items():
                # Handle null values
                if value is None or value == "":
                    cleaned_record[key] = None
                # Strip strings
                elif isinstance(value, str):
                    cleaned_record[key] = value.strip()
                else:
                    cleaned_record[key] = value

            cleaned.append(cleaned_record)

        # Remove exact duplicates
        seen = set()
        unique = []
        for record in cleaned:
            record_hash = json.dumps(record, sort_keys=True)
            if record_hash not in seen:
                seen.add(record_hash)
                unique.append(record)

        self._log.debug("data_cleaned", original=len(data), cleaned=len(unique))
        return unique

    async def _transform_data(
        self,
        data: Any,
        transformations: list[dict[str, Any]]
    ) -> Any:
        """Apply transformations to data.

        Args:
            data: Data to transform
            transformations: List of transformations

        Returns:
            Transformed data
        """
        self._log.debug("transforming_data", transformations=len(transformations))

        # Use data_transform skill
        result = await self._skill_invoker.invoke(
            skill_id="data_transform",
            parameters={
                "data": data,
                "transformations": transformations,
            },
            agent_id=self.agent_id
        )

        return result.get("data", data)

    async def _analyze_data(
        self,
        data: Any,
        config: dict[str, Any]
    ) -> dict[str, Any]:
        """Analyze data statistically.

        Args:
            data: Data to analyze
            config: Analysis configuration

        Returns:
            Analysis results
        """
        self._log.debug("analyzing_data")

        if not isinstance(data, list) or not data:
            return {"error": "No data to analyze"}

        analysis = {
            "record_count": len(data),
            "sample": data[:5] if len(data) > 5 else data,
        }

        # Numeric analysis
        if data and isinstance(data[0], dict):
            numeric_stats = {}
            for key in data[0].keys():
                values = [r.get(key) for r in data if r.get(key) is not None and isinstance(r.get(key), (int, float))]
                if values:
                    numeric_stats[key] = {
                        "count": len(values),
                        "min": min(values),
                        "max": max(values),
                        "mean": sum(values) / len(values),
                    }

            if numeric_stats:
                analysis["numeric_statistics"] = numeric_stats

            # Categorical analysis
            categorical_stats = {}
            for key in data[0].keys():
                values = [r.get(key) for r in data if r.get(key) is not None]
                if values and not isinstance(values[0], (int, float)):
                    value_counts = {}
                    for v in values:
                        value_counts[str(v)] = value_counts.get(str(v), 0) + 1
                    categorical_stats[key] = {
                        "unique_count": len(value_counts),
                        "top_values": sorted(value_counts.items(), key=lambda x: x[1], reverse=True)[:5]
                    }

            if categorical_stats:
                analysis["categorical_statistics"] = categorical_stats

        # Use math_compute for additional analysis if needed
        if config.get("correlation_analysis") and len(data) > 1:
            # Simple correlation analysis
            analysis["correlations"] = self._calculate_correlations(data)

        return analysis

    def _calculate_correlations(self, data: list[dict]) -> dict[str, Any]:
        """Calculate correlations between numeric columns."""
        if not data or not isinstance(data[0], dict):
            return {}

        # Get numeric columns
        numeric_cols = []
        for key in data[0].keys():
            if any(isinstance(r.get(key), (int, float)) for r in data if r.get(key) is not None):
                numeric_cols.append(key)

        if len(numeric_cols) < 2:
            return {}

        # Calculate simple correlations
        correlations = {}
        for i, col1 in enumerate(numeric_cols):
            for col2 in numeric_cols[i+1:]:
                values1 = [r.get(col1) for r in data if r.get(col1) is not None and isinstance(r.get(col1), (int, float))]
                values2 = [r.get(col2) for r in data if r.get(col2) is not None and isinstance(r.get(col2), (int, float))]

                if len(values1) == len(values2) and len(values1) > 1:
                    # Simple correlation calculation
                    mean1 = sum(values1) / len(values1)
                    mean2 = sum(values2) / len(values2)

                    numerator = sum((v1 - mean1) * (v2 - mean2) for v1, v2 in zip(values1, values2))
                    denom1 = sum((v1 - mean1) ** 2 for v1 in values1) ** 0.5
                    denom2 = sum((v2 - mean2) ** 2 for v2 in values2) ** 0.5

                    if denom1 > 0 and denom2 > 0:
                        correlation = numerator / (denom1 * denom2)
                        correlations[f"{col1}_vs_{col2}"] = round(correlation, 4)

        return correlations

    async def _export_data(
        self,
        data: Any,
        config: dict[str, Any]
    ) -> dict[str, Any]:
        """Export data to destination.

        Args:
            data: Data to export
            config: Export configuration

        Returns:
            Export results
        """
        self._log.debug("exporting_data", format=config.get("format", "json"))

        format_type = config.get("format", "json")
        destination = config.get("destination", "memory")

        if destination == "file":
            # Write to file
            file_path = config.get("path", f"output.{format_type}")

            result = await self._skill_invoker.invoke(
                skill_id="file_write",
                parameters={
                    "path": file_path,
                    "content": self._format_data(data, format_type),
                    "format": format_type,
                },
                agent_id=self.agent_id
            )

            return {
                "destination": "file",
                "path": file_path,
                "format": format_type,
                "success": result.get("success", False),
                "bytes_written": result.get("bytes_written", 0),
            }

        elif destination == "memory":
            return {
                "destination": "memory",
                "format": format_type,
                "data": self._format_data(data, format_type),
                "record_count": len(data) if isinstance(data, list) else 1,
            }

        else:
            raise ValueError(f"Unknown destination: {destination}")

    def _format_data(self, data: Any, format_type: str) -> str:
        """Format data for export."""
        if format_type == "json":
            return json.dumps(data, indent=2, default=str)
        elif format_type == "csv":
            return self._to_csv(data)
        else:
            return str(data)

    def _to_csv(self, data: Any) -> str:
        """Convert data to CSV format."""
        if not isinstance(data, list) or not data:
            return ""

        if not isinstance(data[0], dict):
            return "value\n" + "\n".join(str(r) for r in data)

        headers = list(data[0].keys())
        lines = [",".join(headers)]

        for record in data:
            values = [str(record.get(h, "")).replace(",", ";") for h in headers]
            lines.append(",".join(values))

        return "\n".join(lines)

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        self._log.info("data_agent_cleaning_up")
        await self._skill_invoker.cleanup()
        self._data_state.clear()
        self._log.info("data_agent_cleaned_up")

    def to_dict(self) -> dict[str, Any]:
        """Convert agent to dictionary representation."""
        base_dict = super().to_dict()
        base_dict["data_state"] = self._data_state
        return base_dict
