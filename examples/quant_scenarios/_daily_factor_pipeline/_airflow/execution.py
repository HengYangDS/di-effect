"""Airflow execution helpers for the quant daily factor example."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_orchestration.platforms.airflow import build_airflow_projection_bundle
from di_effect_orchestration.platforms.xcom import cleanup_external_payloads
from di_effect_orchestration.platforms.xcom import externalize_payload
from di_effect_orchestration.platforms.xcom import materialize_payload
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from examples.quant_scenarios._daily_factor_pipeline._airflow.context import _AirflowStepContext
from examples.quant_scenarios._daily_factor_pipeline._airflow.context import (
    _build_airflow_step_context,
)
from examples.quant_scenarios._daily_factor_pipeline._airflow.pipeline import (
    _build_quant_daily_airflow_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.io import _build_io_manager
from examples.quant_scenarios._daily_factor_pipeline.dolphindb import _connect_dolphindb_from_env
from examples.quant_scenarios._daily_factor_pipeline.mysql import _connect_mysql_from_env

# ============================================================================
# Private Helpers
# ============================================================================


def _export_airflow_payload(spec: PipelineSpec) -> Dict[str, object]:
    """Build export airflow payload."""
    compiled = compile_orchestration_source(spec, None)
    bundle = build_airflow_projection_bundle(compiled, include_dag=False)
    return dict(bundle.projection('payload'))


def _run_quant_daily_airflow_step(*, step_name: str, **context: object) -> object:
    """Run a named Airflow step with the quant daily factor pipeline."""
    step_ctx = _build_airflow_step_context(context)
    spec = _build_quant_daily_airflow_pipeline(
        checkpoint_path=step_ctx.base_dir / 'snapshot_checkpoint.json',
        trade_date=step_ctx.trade_date,
    )
    dataset_producers = _build_dataset_producers(spec)
    step = spec.step(step_name)
    meta = step.metadata or {}

    if step.name == 'cleanup_xcom':
        return _run_airflow_cleanup(step_ctx)
    if 'source.type' in meta or 'sink.type' in meta:
        return _run_airflow_io_step(
            step=step,
            meta=meta,
            dataset_producers=dataset_producers,
            context=context,
            step_ctx=step_ctx,
        )
    return _run_airflow_python_step(
        step=step,
        dataset_producers=dataset_producers,
        context=context,
        step_ctx=step_ctx,
    )


def _step_output_key(step: StepSpec) -> str:
    """Build step output key."""
    outputs = getattr(step, 'outputs', None)
    if outputs:
        return outputs[0]
    return getattr(step, 'name', 'step')


def _build_dataset_producers(spec: PipelineSpec) -> Dict[str, str]:
    """Build dataset producers."""
    producers: Dict[str, str] = {}
    for step_spec in spec.ordered_steps():
        producers[_step_output_key(step_spec)] = step_spec.name
    return producers


def _resolve_sink_meta(meta: Mapping[str, object], *, base_dir: Path) -> Dict[str, object]:
    """Resolve sink meta."""
    resolved = dict(meta)
    if 'sink.path' in resolved:
        original = Path(str(resolved['sink.path']))
        resolved['sink.path'] = str(base_dir / original.name)
    return resolved


def _run_airflow_cleanup(step_ctx: _AirflowStepContext) -> Dict[str, object]:
    """Run airflow cleanup."""
    removed = cleanup_external_payloads(base_dir=step_ctx.base_dir, run_id=step_ctx.run_id)
    return {'removed': removed}


def _run_airflow_io_step(
    *,
    step: StepSpec,
    meta: Mapping[str, object],
    dataset_producers: Mapping[str, str],
    context: Mapping[str, object],
    step_ctx: _AirflowStepContext,
) -> object:
    """Run airflow io step."""
    resolved_meta = _resolve_sink_meta(meta, base_dir=step_ctx.base_dir)
    mysql_conn = None
    ddb_session = None
    ddb_session, ddb_enabled = _connect_dolphindb_from_env()
    try:
        if 'source.type' in resolved_meta:
            mysql_conn = _connect_mysql_from_env()
        io_manager = _build_io_manager(
            mysql_conn=mysql_conn,
            ddb_session=ddb_session,
            base_dir=step_ctx.base_dir,
            ddb_enabled=ddb_enabled,
        )
        if 'source.type' in resolved_meta:
            output = io_manager.read(resolved_meta)
            return externalize_payload(
                output,
                base_dir=step_ctx.base_dir,
                key=step.name,
                run_id=step_ctx.run_id,
                attempt=step_ctx.attempt,
            )
        inputs = _pull_inputs_from_xcom(
            step=step, dataset_producers=dataset_producers, context=context
        )
        if not inputs:
            raise ValueError('sink step requires inputs')
        return io_manager.write(resolved_meta, inputs[0])
    finally:
        if mysql_conn is not None:
            closer = getattr(mysql_conn, 'close', None)
            if callable(closer):
                closer()
        if ddb_session is not None:
            closer = getattr(ddb_session, 'close', None)
            if callable(closer):
                closer()


def _run_airflow_python_step(
    *,
    step: StepSpec,
    dataset_producers: Mapping[str, str],
    context: Mapping[str, object],
    step_ctx: _AirflowStepContext,
) -> object:
    """Run airflow python step."""
    inputs = _pull_inputs_from_xcom(step=step, dataset_producers=dataset_producers, context=context)
    output = step.fn(*inputs)
    return externalize_payload(
        output,
        base_dir=step_ctx.base_dir,
        key=step.name,
        run_id=step_ctx.run_id,
        attempt=step_ctx.attempt,
    )


def _pull_inputs_from_xcom(
    *,
    step: StepSpec,
    dataset_producers: Mapping[str, str],
    context: Mapping[str, object],
) -> List[object]:
    """Pull inputs from xcom."""
    inputs: List[object] = []
    ti = context.get('ti')
    if ti is None:
        raise RuntimeError('Airflow task instance not found in context')
    for name in getattr(step, 'inputs', ()) or ():
        producer = dataset_producers.get(name)
        if producer is None:
            raise KeyError(f'No producer found for dataset {name!r}')
        inputs.append(materialize_payload(ti.xcom_pull(task_ids=producer)))
    return inputs
