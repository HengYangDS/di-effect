"""Prefect flow for the quant daily E2E pipeline."""

from prefect import flow
from prefect import task

from examples.data_platform.quant_daily_e2e import build_quant_daily_e2e_payload


@task(name='run_quant_daily_e2e')
def run_quant_daily_e2e() -> dict:
    return build_quant_daily_e2e_payload()


@flow(name='a_share_daily_e2e')
def quant_daily_flow() -> dict:
    return run_quant_daily_e2e()


if __name__ == '__main__':
    quant_daily_flow()
