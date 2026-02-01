"""Minimal pipeline export example (Mermaid)."""

import di_effect_data.pipeline as pipeline_module


@pipeline_module.step

def extract() -> int:
    return 1


@pipeline_module.step

def transform(value: int) -> int:
    return value + 1


def build_mermaid() -> str:
    spec = pipeline_module.pipeline('etl').steps(extract, transform).build()
    return pipeline_module.export_mermaid(spec)


if __name__ == '__main__':
    build_mermaid()
