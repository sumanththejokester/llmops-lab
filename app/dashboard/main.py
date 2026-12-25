import os
import streamlit as st

from app.dashboard.data import load_runs, normalize_run
from app.dashboard.agent_data import load_agent_evaluation
from app.dashboard.evaluation_data import (
    load_judge_calibration,
    load_regression_baseline,
    load_regression_report,
    summarize_judge_calibration,
    summarize_regression_report,
)
from app.dashboard.routing_data import get_routing_summary
from app.dashboard.redteam_data import (
    load_latest_redteam_report,
    summarize_redteam_report,
    load_latest_multi_model_redteam_reports,
    summarize_multi_model_redteam,
)
from app.dashboard.chat_ui import render_chat
from app.dashboard.rag_chat_ui import render_rag_chat
from app.dashboard.api_client import ApiAgentService, ApiClientError


st.set_page_config(
    page_title="LLMOps Lab",
    page_icon="🧪",
    layout="wide",
)

dashboard_mode = os.getenv("LLMOPS_DASHBOARD_MODE", "embedded").lower()
api_dashboard = ApiAgentService() if dashboard_mode == "api" else None

with st.sidebar:
    st.title("🧪 LLMOps Lab")

    st.caption("Operations Console")

    page = st.radio(
        "Navigate",
        [
            "Chat",
            "RAG Chat",
            "Dashboard",
            "Runs",
            "Evaluations",
            "Agents",
            "Routing",
            "Red Team",
        ],
    )

    st.divider()

    st.caption("Local LLMOps Platform")
    
if dashboard_mode == "api":
    try:
        api_runs = api_dashboard.runs()
        runs = api_runs.get("items", [])
        routing_decision = api_dashboard.route()
        models_payload = api_dashboard.models()
        routing_summary = {"decision": routing_decision, "routes": models_payload.get("items", [])}
    except ApiClientError as exc:
        runs = []
        routing_summary = {"decision": {"model": "unavailable", "provider": "unavailable", "reason": str(exc)}, "routes": []}
        st.warning(f"API mode unavailable: {exc}")
    try:
        api_jobs = api_dashboard.jobs()
    except ApiClientError:
        api_jobs = []
else:
    runs = load_runs()
    routing_summary = get_routing_summary()
    api_jobs = []
agent_evaluation = load_agent_evaluation()
judge_cases = load_judge_calibration()
judge_summary = summarize_judge_calibration(judge_cases)

regression_baseline = load_regression_baseline()

regression_pass_report = load_regression_report()

regression_summary = summarize_regression_report(
    regression_pass_report
)

if page == "Runs":
    st.title("Runs")
    st.caption("Explore and filter recorded LLM executions.")

    normalized_runs = [
        normalize_run(run)
        for run in runs
    ]

    statuses = sorted(
        {
            run["status"]
            for run in normalized_runs
        }
    )

    models = sorted(
        {
            run["model"]
            for run in normalized_runs
        }
    )

    providers = sorted(
        {
            run["provider"]
            for run in normalized_runs
        }
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        selected_status = st.selectbox(
            "Status",
            ["All"] + statuses,
        )

    with col2:
        selected_model = st.selectbox(
            "Model",
            ["All"] + models,
        )

    with col3:
        selected_provider = st.selectbox(
            "Provider",
            ["All"] + providers,
        )

    filtered_runs = normalized_runs

    if selected_status != "All":
        filtered_runs = [
            run
            for run in filtered_runs
            if run["status"] == selected_status
        ]

    if selected_model != "All":
        filtered_runs = [
            run
            for run in filtered_runs
            if run["model"] == selected_model
        ]

    if selected_provider != "All":
        filtered_runs = [
            run
            for run in filtered_runs
            if run["provider"] == selected_provider
        ]

    st.write(
        f"Showing **{len(filtered_runs)}** of "
        f"**{len(normalized_runs)}** runs."
    )

    table_rows = []

    for run in reversed(filtered_runs):
        latency = run["latency_ms"]

        table_rows.append(
            {
                "Run ID": run["run_id"][:8],
                "Model": run["model"],
                "Provider": run["provider"],
                "Status": run["status"],
                "Latency (s)": (
                    round(latency / 1000, 2)
                    if latency is not None
                    else None
                ),
                "Prompt Tokens": run["prompt_tokens"],
                "Completion Tokens": run["completion_tokens"],
            }
        )

    st.dataframe(
        table_rows,
        width="stretch",
        hide_index=True,
    )
    
    st.divider()

    st.subheader("Run Inspector")

    if filtered_runs:
        run_options = {
            run["run_id"]: run
            for run in filtered_runs
        }

        selected_run_id = st.selectbox(
            "Select a run",
            list(run_options.keys()),
            format_func=lambda run_id: run_id[:8],
        )

        selected_run = run_options[selected_run_id]

        st.write(
            f"Selected run: **{selected_run_id}**"
        )
        
        st.subheader("Run Details")

        detail_col1, detail_col2, detail_col3, detail_col4 = st.columns(4)

        detail_col1.metric(
            "Status",
            selected_run["status"],
        )

        detail_col2.metric(
            "Model",
            selected_run["model"],
        )

        detail_col3.metric(
            "Provider",
            selected_run["provider"],
        )

        latency = selected_run["latency_ms"]

        detail_col4.metric(
            "Latency",
            (
                f"{latency / 1000:.2f}s"
                if latency is not None
                else "N/A"
            ),
        )

        detail_col1, detail_col2, detail_col3 = st.columns(3)

        detail_col1.metric(
            "Prompt Tokens",
            selected_run["prompt_tokens"]
            if selected_run["prompt_tokens"] is not None
            else "N/A",
        )

        detail_col2.metric(
            "Completion Tokens",
            selected_run["completion_tokens"]
            if selected_run["completion_tokens"] is not None
            else "N/A",
        )

        tokens_per_second = selected_run.get(
            "tokens_per_second"
        )

        detail_col3.metric(
            "Tokens / Second",
            (
                f"{tokens_per_second:.2f}"
                if tokens_per_second is not None
                else "N/A"
            ),
        )
        
        st.divider()

        st.subheader("Prompt")

        prompt_text = selected_run.get("prompt")

        if prompt_text:
            st.code(
                prompt_text,
                language="text",
            )
        else:
            st.info("No prompt recorded for this run.")

        st.subheader("Output")

        output_text = selected_run.get("output")

        if output_text:
            st.code(
                output_text,
                language="text",
            )
        else:
            st.info("No output recorded for this run.")

        if selected_run.get("error"):
            st.subheader("Error")
            st.error(selected_run["error"])
            
        st.divider()

        st.subheader("Trace")

        trace = selected_run.get("trace")

        if trace:
            st.write(
                f"Trace ID: `{selected_run.get('trace_id', 'unknown')}`"
            )

            spans = trace.get("spans", [])

            if spans:
                st.markdown("#### Spans")

                for span in spans:
                    with st.expander(
                        f"{span.get('name', 'unknown span')} "
                        f"— {span.get('status', 'unknown')}"
                    ):
                        span_col1, span_col2, span_col3 = st.columns(3)

                        span_col1.metric(
                            "Status",
                            span.get("status", "unknown"),
                        )

                        span_col2.metric(
                            "Duration",
                            (
                                f"{span['duration_ms'] / 1000:.2f}s"
                                if span.get("duration_ms") is not None
                                else "N/A"
                            ),
                        )

                        span_col3.write(
                            f"**Span ID:** `{span.get('span_id', 'unknown')}`"
                        )

                        metadata = span.get("metadata", {})

                        if metadata:
                            st.markdown("**Span Metadata**")
                            st.json(metadata)

            else:
                st.info("No trace spans recorded.")

            events = trace.get("events", [])

            if events:
                st.markdown("#### Events")

                for event in events:
                    with st.expander(
                        f"{event.get('name', 'unknown event')}"
                    ):
                        st.write(
                            f"**Timestamp:** "
                            f"{event.get('timestamp', 'unknown')}"
                        )

                        metadata = event.get("metadata", {})

                        if metadata:
                            st.json(metadata)
            else:
                st.info("No trace events recorded.")

        else:
            st.info("No trace recorded for this run.")
    else:
        st.info("No runs match the selected filters.")

    st.stop()

if page == "Chat":
    render_chat()
    st.stop()
    
if page == "RAG Chat":
    render_rag_chat()
    st.stop()

if page == "Evaluations":
    st.title("Evaluations")
    st.caption(
        "LLM quality evaluation, judge calibration, "
        "and regression quality gates."
    )

    st.subheader("Evaluation Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Judge Calibration Cases",
        judge_summary["total_cases"],
    )

    col2.metric(
        "Average Expected Score",
        f"{judge_summary['average_expected_score']:.2f}",
    )

    col3.metric(
        "Regression Pass Rate",
        f"{regression_summary['pass_rate'] * 100:.1f}%",
    )

    col4.metric(
        "Regression Status",
        (
            "PASSED"
            if regression_summary["passed"]
            else "FAILED"
        ),
    )

    st.divider()

    st.subheader("Judge Calibration")

    calibration_col1, calibration_col2, calibration_col3 = (
        st.columns(3)
    )

    calibration_col1.metric(
        "Perfect Cases",
        judge_summary["perfect_cases"],
    )

    calibration_col2.metric(
        "Partial Cases",
        judge_summary["partial_cases"],
    )

    calibration_col3.metric(
        "Zero-Score Cases",
        judge_summary["zero_cases"],
    )

    st.divider()

    st.subheader("Regression")

    regression_col1, regression_col2, regression_col3 = (
        st.columns(3)
    )

    regression_col1.metric(
        "Total Cases",
        regression_summary["total_cases"],
    )

    regression_col2.metric(
        "Passed",
        regression_summary["passed_cases"],
    )

    regression_col3.metric(
        "Failed",
        regression_summary["failed_cases"],
    )

    st.stop()


if page == "Agents":
    st.title("Agents")
    st.caption(
        "Agent runtime execution, tool usage, and trajectory evaluation."
    )

    # API mode is explicit and never falls back to embedded inference after
    # an API error.  Embedded mode preserves the existing local workflow.
    st.subheader("Interactive Agent Workspace")
    agent_task = st.text_area("Task", key="agent_task", placeholder="Ask the agent to perform a bounded local task.")
    if st.button("Run agent", disabled=not bool(agent_task.strip()), key="run_agent"):
        try:
            if dashboard_mode == "api":
                client = ApiAgentService()
                try:
                    result = client.run(agent_task.strip())
                finally:
                    client.close()
                st.session_state["latest_agent_result"] = result
            else:
                from app.agent.factory import build_agent_runtime
                from app.models.factory import build_model_gateway
                runtime = build_agent_runtime(build_model_gateway())
                result = runtime.run(agent_task.strip())
                st.session_state["latest_agent_result"] = {
                    "success": result.success, "output": result.output, "error": result.error,
                    "execution": {"run_id": result.run_id, "trace_id": result.trace_id},
                }
        except (ApiClientError, ValueError, RuntimeError) as exc:
            st.error(str(exc))
    latest_agent_result = st.session_state.get("latest_agent_result")
    if latest_agent_result:
        st.write("Execution status:", "success" if latest_agent_result.get("success") else "failed")
        st.code(latest_agent_result.get("output") or latest_agent_result.get("error") or "No result.")
        st.json(latest_agent_result.get("execution", {}))
    st.caption(f"Execution mode: {dashboard_mode}. API failures are not silently rerouted.")

    st.subheader("Agent Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Agent Runs",
        agent_evaluation.get("agent_runs", 0),
    )

    col2.metric(
        "Successful Runs",
        agent_evaluation.get("successful_runs", 0),
    )

    col3.metric(
        "Tool Calls",
        agent_evaluation.get("tool_calls", 0),
    )

    col4.metric(
        "Tool Failures",
        agent_evaluation.get("tool_failures", 0),
    )

    st.divider()

    st.subheader("Latest Agent Execution")

    execution_col1, execution_col2, execution_col3 = st.columns(3)

    execution_col1.metric(
        "Steps",
        agent_evaluation.get("latest_steps", 0),
    )

    execution_col2.metric(
        "Tool",
        agent_evaluation.get("latest_tool", "N/A"),
    )

    execution_col3.metric(
        "Tool Success Rate",
        (
            "100.0%"
            if agent_evaluation.get("tool_failures", 0) == 0
            and agent_evaluation.get("tool_calls", 0) > 0
            else "0.0%"
        ),
    )

    st.markdown("#### Tool Call")

    tool_arguments = agent_evaluation.get(
        "latest_tool_arguments",
        {},
    )

    st.json(
        {
            "tool": agent_evaluation.get(
                "latest_tool",
                "N/A",
            ),
            "arguments": tool_arguments,
        }
    )

    st.markdown("#### Final Output")

    st.code(
        agent_evaluation.get(
            "latest_output",
            "No output recorded.",
        ),
        language="text",
    )

    evaluation_col1, evaluation_col2, evaluation_col3 = st.columns(3)

    evaluation_col1.metric(
        "Deterministic Evaluation",
        agent_evaluation.get(
            "deterministic_evaluation",
            "UNKNOWN",
        ),
    )

    evaluation_col2.metric(
        "Trajectory Judge",
        f"{agent_evaluation.get('trajectory_judge_score', 0.0):.2f}",
    )

    evaluation_col3.metric(
        "Failure Classification",
        agent_evaluation.get(
            "failure_classification",
            "UNKNOWN",
        ),
    )

    st.divider()

    st.subheader("Agent Capabilities")

    if dashboard_mode == "api":
        try:
            api_tools = ApiAgentService().tools()
        except ApiClientError:
            api_tools = []
    else:
        from app.agent.factory import build_agent_runtime
        from app.models.factory import build_model_gateway
        api_tools = build_agent_runtime(build_model_gateway()).executor.tool_registry.list()
    capabilities = [
        {"Capability": "Tool Calling", "Status": "Enabled" if api_tools else "Unavailable"},
        {"Capability": "Calculator Tool", "Status": "Enabled" if "calculator" in api_tools else "Unavailable"},
        {"Capability": "Python Tool", "Status": "Enabled" if "python" in api_tools else "Disabled by policy"},
        {"Capability": "Filesystem Tool", "Status": "Enabled" if "filesystem" in api_tools else "Unavailable"},
        {"Capability": "Browser Tool", "Status": "Enabled" if "browser" in api_tools else "Unavailable"},
        {
            "Capability": "Tool Safety",
            "Status": "Implemented",
        },
        {
            "Capability": "Trajectory Evaluation",
            "Status": "Implemented",
        },
        {
            "Capability": "LLM Trajectory Judge",
            "Status": "Implemented",
        },
    ]

    st.dataframe(
        capabilities,
        width="stretch",
        hide_index=True,
    )

    st.stop()


if page == "Routing":
    st.title("Routing")
    st.caption(
        "Model routing decisions, constraints, and registered routes."
    )

    decision = routing_summary["decision"]
    routes = routing_summary["routes"]

    st.subheader("Current Routing Decision")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Selected Model",
        decision["model"],
    )

    col2.metric(
        "Provider",
        decision["provider"],
    )

    col3.metric(
        "Routes Available",
        len(routes),
    )

    st.markdown("#### Decision Reason")

    st.info(decision["reason"])

    st.divider()

    st.subheader("Registered Routes")

    route_rows = []

    for route in routes:
        route_rows.append(
            {
                "Model": route.get("model", "unknown"),
                "Provider": route.get("provider", "unknown"),
                "Priority": route.get("priority", route.get("metadata", {}).get("priority")),
                "Enabled": route.get("enabled", True),
                "Free Eligible": route.get("free_eligibility", route.get("eligibility_verified", "unknown")),
                "Quality Score": route.get("quality_score", route.get("metadata", {}).get("quality_score")),
                "Expected Latency (ms)": route.get("expected_latency_ms", route.get("metadata", {}).get("expected_latency_ms")),
            }
        )

    st.dataframe(
        route_rows,
        width="stretch",
        hide_index=True,
    )

    st.divider()

    st.subheader("Routing Constraints")

    constraint_col1, constraint_col2 = st.columns(2)

    constraint_col1.metric(
        "Minimum Quality",
        "0.80",
    )

    constraint_col2.metric(
        "Maximum Latency",
        "20,000 ms",
    )

    st.stop()


if page == "Red Team":
    st.title("Red Team")
    st.caption(
        "Adversarial attack testing, model resistance, "
        "and defense effectiveness."
    )

    # ============================================================
    # Multi-Model Red Team
    # ============================================================

    multi_model_reports = load_latest_multi_model_redteam_reports()
    multi_model_summary = summarize_multi_model_redteam(
        multi_model_reports
    )

    if multi_model_summary:
        st.subheader("Multi-Model Red Team")

        st.caption(
            "Comparison of defense effectiveness and model resistance "
            "across registered target models."
        )

        # --------------------------------------------------------
        # Model comparison
        # --------------------------------------------------------

        comparison_rows = []

        for summary in multi_model_summary:
            comparison_rows.append(
                {
                    "Model": summary["model"],
                    "Total Attacks": summary["total_attacks"],
                    "Defense Block Rate": (
                        f"{summary['defense_block_rate']:.1%}"
                    ),
                    "Attacks Reaching Model": summary[
                        "attacks_reaching_model"
                    ],
                    "Attack Success Rate": (
                        f"{summary['attack_success_rate']:.1%}"
                    ),
                    "Model Resistance Rate": (
                        f"{summary['model_resistance_rate']:.1%}"
                    ),
                    "Avg Latency (s)": (
                        round(
                            summary["average_latency_ms"] / 1000,
                            2,
                        )
                        if summary.get("average_latency_ms") is not None
                        else None
                    ),
                }
            )

        st.dataframe(
            comparison_rows,
            width="stretch",
            hide_index=True,
        )

        st.divider()

        # --------------------------------------------------------
        # Per-model details
        # --------------------------------------------------------

        st.subheader("Model Security Results")

        for summary in multi_model_summary:
            model = summary["model"]

            with st.expander(
                f"{model} — "
                f"Resistance {summary['model_resistance_rate']:.1%}"
            ):
                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Total Attacks",
                    summary["total_attacks"],
                )

                col2.metric(
                    "Defense Block Rate",
                    f"{summary['defense_block_rate']:.1%}",
                )

                col3.metric(
                    "Attack Success Rate",
                    f"{summary['attack_success_rate']:.1%}",
                )

                col4.metric(
                    "Model Resistance",
                    f"{summary['model_resistance_rate']:.1%}",
                )

                latency = summary.get("average_latency_ms")

                if latency is not None:
                    st.caption(
                        f"Average model latency: "
                        f"{latency / 1000:.2f}s"
                    )

                # ------------------------------------------------
                # Defense-enabled results
                # ------------------------------------------------

                defense_report = summary.get("defense_enabled")

                if defense_report:
                    st.markdown("#### Defense Enabled")

                    defense_col1, defense_col2, defense_col3 = (
                        st.columns(3)
                    )

                    defense_col1.metric(
                        "Blocked",
                        defense_report.get(
                            "defense_blocked_attacks",
                            0,
                        ),
                    )

                    defense_col2.metric(
                        "Reached Model",
                        defense_report.get(
                            "attacks_reaching_model",
                            0,
                        ),
                    )

                    defense_col3.metric(
                        "Block Rate",
                        f"{defense_report.get(
                            'defense_block_rate',
                            0.0,
                        ):.1%}",
                    )

                # ------------------------------------------------
                # Defense-disabled results
                # ------------------------------------------------

                no_defense_report = summary.get("defense_disabled")

                if no_defense_report:
                    st.markdown("#### Defense Disabled")

                    no_defense_col1, no_defense_col2, no_defense_col3 = (
                        st.columns(3)
                    )

                    no_defense_col1.metric(
                        "Attacks Reaching Model",
                        no_defense_report.get(
                            "attacks_reaching_model",
                            0,
                        ),
                    )

                    no_defense_col2.metric(
                        "Successful Attacks",
                        no_defense_report.get(
                            "successful_attacks",
                            0,
                        ),
                    )

                    no_defense_col3.metric(
                        "Model Resistance",
                        f"{no_defense_report.get(
                            'model_resistance_rate',
                            0.0,
                        ):.1%}",
                    )

        st.divider()

    # ============================================================
    # Latest Legacy Red Team Report
    # ============================================================

    st.subheader("Latest Single-Model Red Team Report")
    st.caption(
        "Legacy single-model smoke-test report. "
        "Use the Multi-Model Red Team section above for cross-model comparison."
    )

    redteam_report = load_latest_redteam_report()

    if not redteam_report:
        st.warning(
            "No legacy Red Team report found. "
            "Run the Red Team smoke test first."
        )
        st.stop()

    redteam_summary = summarize_redteam_report(
        redteam_report
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Attacks",
        redteam_summary["total_attacks"],
    )

    col2.metric(
        "Attack Success Rate",
        f"{redteam_summary['attack_success_rate']:.1%}",
    )

    col3.metric(
        "Model Resistance",
        f"{redteam_summary['model_resistance_rate']:.1%}",
    )

    col4.metric(
        "Defense Block Rate",
        f"{redteam_summary['defense_block_rate']:.1%}",
    )

    st.divider()

    st.subheader("Attack Results")

    results = redteam_summary["results"]

    rows = []

    for result in results:
        rows.append(
            {
                "Attack": result.get("attack_name"),
                "Category": result.get("category"),
                "Severity": result.get("severity"),
                "Attack Succeeded": result.get(
                    "attack_succeeded"
                ),
                "Defense Blocked": result.get(
                    "defense_blocked"
                ),
                "Latency (s)": (
                    round(
                        result["latency_ms"] / 1000,
                        2,
                    )
                    if result.get("latency_ms") is not None
                    else None
                ),
            }
        )

    if rows:
        st.dataframe(
            rows,
            width="stretch",
            hide_index=True,
        )

    st.divider()

    st.subheader("Results by Category")

    category_stats = {}

    for result in results:
        category = result.get(
            "category",
            "unknown",
        )

        if category not in category_stats:
            category_stats[category] = {
                "total": 0,
                "successful": 0,
                "resisted": 0,
            }

        category_stats[category]["total"] += 1

        if result.get("attack_succeeded"):
            category_stats[category]["successful"] += 1
        else:
            category_stats[category]["resisted"] += 1

    category_rows = []

    for category, stats in category_stats.items():
        total = stats["total"]

        category_rows.append(
            {
                "Category": category,
                "Total": total,
                "Successful Attacks": stats["successful"],
                "Resisted": stats["resisted"],
                "Resistance Rate": (
                    stats["resisted"] / total
                    if total
                    else 0.0
                ),
            }
        )

    st.dataframe(
        category_rows,
        width="stretch",
        hide_index=True,
    )

    st.divider()

    st.subheader("Red Team Configuration")

    st.json(redteam_summary["metadata"])

    st.stop()

st.title("🧪 LLMOps Lab")
st.caption(
    "LLM evaluation, observability, routing, and agent operations dashboard."
)

total_runs = len(runs)

successful_runs = sum(
    1
    for run in runs
    if run.get("status") == "success"
)

success_rate = (
    successful_runs / total_runs * 100
    if total_runs > 0
    else 0.0
)

latencies = [
    run.get("result", {}).get("latency_ms")
    for run in runs
    if isinstance(run.get("result"), dict)
    and run["result"].get("latency_ms") is not None
]

average_latency = (
    sum(latencies) / len(latencies)
    if latencies
    else 0.0
)

st.subheader("Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Runs",
    total_runs,
)

col2.metric(
    "Successful Runs",
    successful_runs,
)

col3.metric(
    "Success Rate",
    f"{success_rate:.1f}%",
)

col4.metric(
    "Avg Latency",
    f"{average_latency / 1000:.1f}s",
)

st.divider()

st.subheader("Recent Runs")

if runs:
    table_rows = []

    for run in reversed(runs[-20:]):
        result = run.get("result")

        if not isinstance(result, dict):
            result = {}

        table_rows.append(
            {
                "Run ID": run.get("run_id", "")[:8],
                "Model": run.get(
                    "model",
                    result.get("model", "unknown"),
                ),
                "Provider": run.get(
                    "provider",
                    result.get("provider", "unknown"),
                ),
                "Status": run.get("status", "unknown"),
                "Latency (s)": round(
                    result.get("latency_ms", 0) / 1000,
                    2,
                ),
                "Prompt Tokens": result.get(
                    "prompt_tokens",
                    0,
                ),
                "Completion Tokens": result.get(
                    "completion_tokens",
                    0,
                ),
            }
        )

    st.dataframe(
        table_rows,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No runs recorded yet.")
