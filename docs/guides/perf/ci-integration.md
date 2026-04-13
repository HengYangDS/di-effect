# CI Integration for Benchmarks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Performance Guides Index](README.md)

## Overview

Integrate benchmark regression detection into CI/CD pipelines to catch performance degradations
before they reach production.

Note: CI workflows are currently disabled in this repo; treat the workflows below as templates for
when CI is re-enabled.

______________________________________________________________________

## Concurrency + Large-Graph Regression Gate (Recommended)

Use a dedicated threshold for the `concurrency_graph` benchmark group:

```bash
python -m pytest tests/benchmarks/test_concurrency_graph.py -o addopts="" --benchmark-only \
  --benchmark-json=var/benchmarks/latest-concurrency.json -v

python -m scripts.benchmarks.compare \
  --current var/benchmarks/latest-concurrency.json \
  --threshold 0.15 \
  --fail
```

Rationale:

- `0.20` remains the default broad-suite threshold.
- `0.15` catches thread contention and graph-shape regressions earlier.

______________________________________________________________________

## GitHub Actions Example

### Basic Workflow

```yaml
# .github/workflows/benchmarks.yml
name: Performance Benchmarks

on:
  pull_request:
    branches: [ main, dev ]
  push:
    branches: [ main ]

jobs:
  benchmark:
    runs-on: ubuntu-latest
    timeout-minutes: 30

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: 'pip'

      - name: Install dependencies
        run: |
          pip install -e ".[dev,test]"
          pip install pytest-benchmark

      - name: Run benchmarks
        run: |
          pytest tests/benchmarks/ \
            --benchmark-json=var/benchmarks/latest.json \
            --benchmark-only \
            -v

      - name: Store benchmark results
        uses: actions/upload-artifact@v4
        with:
          name: benchmark-results
          path: var/benchmarks/latest.json

      - name: Restore baseline
        run: |
          # Fetch baseline from your artifact store (S3, GCS, etc.)
          # Example: aws s3 cp s3://benchmarks/current.json var/benchmarks/.baseline/current.json

      - name: Compare against baseline
        run: |
          python -m scripts.benchmarks.compare \
            --threshold 0.20 \
            --fail

      - name: Comment on PR
        if: github.event_name == 'pull_request' && failure()
        uses: actions/github-script@v7
        with:
          script: |
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: 'WARNING: Performance regression detected. Check benchmark results.'
            })
```

### Advanced: Baseline Management

```yaml
# .github/workflows/benchmark-baseline.yml
name: Update Benchmark Baseline

on:
  workflow_dispatch:
    inputs:
      baseline_name:
        description: 'Baseline name'
        required: true
        default: 'release'

jobs:
  update-baseline:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Run benchmarks
        run: |
          pytest tests/benchmarks/ \
            --benchmark-json=var/benchmarks/latest.json \
            --benchmark-only

      - name: Save new baseline
        run: |
          python -m scripts.benchmarks.baseline save \
            ${{ github.event.inputs.baseline_name }}

      - name: Upload baseline artifact
        uses: actions/upload-artifact@v4
        with:
          name: benchmark-baseline
          path: var/benchmarks/.baseline
```

______________________________________________________________________

## GitLab CI Example

### Basic Pipeline

```yaml
# .gitlab-ci.yml
stages:
  - test
  - benchmark

benchmark:
  stage: benchmark
  image: python:3.12-slim
  timeout: 30 minutes

  before_script:
    - pip install -e ".[dev,test]"
    - pip install pytest-benchmark

  script:
    - |
      pytest tests/benchmarks/ \
        --benchmark-json=var/benchmarks/latest.json \
        --benchmark-only \
        -v
    - |
      python -m scripts.benchmarks.compare \
        --threshold 0.20 \
        --fail

  artifacts:
    paths:
      - var/benchmarks/latest.json
    expire_in: 30 days

  only:
    - merge_requests
    - main
```

### Baseline Update Job

```yaml
update_baseline:
  stage: benchmark
  image: python:3.12-slim

  script:
    - |
      pytest tests/benchmarks/ \
        --benchmark-json=var/benchmarks/latest.json \
        --benchmark-only
    - python -m scripts.benchmarks.baseline save release
    - git add var/benchmarks/.baseline/
    - git commit -m "Update benchmark baseline"
    - git push origin HEAD:$CI_COMMIT_REF_NAME

  when: manual
  only:
    - main
```

______________________________________________________________________

## Jenkins Pipeline Example

```groovy
// Jenkinsfile
pipeline {
    agent any

    stages {
        stage('Setup') {
            steps {
                sh 'pip install -e ".[dev,test]"'
                sh 'pip install pytest-benchmark'
            }
        }

        stage('Benchmarks') {
            steps {
                sh '''
                    pytest tests/benchmarks/ \
                        --benchmark-json=var/benchmarks/latest.json \
                        --benchmark-only \
                        -v
                '''
            }
        }

        stage('Compare') {
            steps {
                script {
                    def result = sh(
                        script: '''
                            python -m scripts.benchmarks.compare \
                                --threshold 0.20 \
                                --fail
                        ''',
                        returnStatus: true
                    )

                    if (result != 0) {
                        currentBuild.result = 'UNSTABLE'
                        error('Performance regression detected')
                    }
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'var/benchmarks/latest.json', allowEmptyArchive: true
        }
        failure {
            emailext (
                subject: "Performance Regression: ${env.JOB_NAME} - ${env.BUILD_NUMBER}",
                body: "Check benchmark results at ${env.BUILD_URL}",
                to: 'team@example.com'
            )
        }
    }
}
```

______________________________________________________________________

## Configuration

### Regression Thresholds

Adjust thresholds based on your tolerance:

```python
# scripts/benchmarks/compare.py configuration
DEFAULT_THRESHOLD = 0.20  # 20% regression = fail

# Per-benchmark thresholds (optional)
THRESHOLDS = {
    "test_compilation_without_cache": 0.15,  # Stricter
    "test_simple_resolution": 0.25,  # More lenient
}
```

### Baseline Strategy

Choose a baseline update strategy:

#### Manual (per release)

```bash
python -m scripts.benchmarks.baseline save v1.2.0
```

#### Automatic on main

```yaml
- name: Auto-save baseline
  if: github.ref == 'refs/heads/main'
  run: python -m scripts.benchmarks.baseline save main
```

#### Weekly snapshot

```yaml
on:
  schedule:
  - cron: '0 0 * * 0'  # Sunday midnight
```

______________________________________________________________________

## Notifications

### Slack Integration

```yaml
- name: Notify Slack on regression
  if: failure()
  uses: slackapi/slack-github-action@v1
  with:
    webhook-url: ${{ secrets.SLACK_WEBHOOK }}
    payload: |
      {
        "text": "WARNING: Performance regression detected in ${{ github.repository }}",
        "blocks": [
          {
            "type": "section",
            "text": {
              "type": "mrkdwn",
              "text": "*PR*: ${{ github.event.pull_request.html_url }}\n*Author*: ${{ github.actor }}"
            }
          }
        ]
      }
```

### Email Alerts

```yaml
- name: Send email on regression
  if: failure()
  uses: dawidd6/action-send-mail@v3
  with:
    server_address: smtp.example.com
    server_port: 587
    username: ${{ secrets.SMTP_USER }}
    password: ${{ secrets.SMTP_PASSWORD }}
    subject: "Performance Regression: ${{ github.repository }}"
    body: |
      Performance regression detected in PR #${{ github.event.pull_request.number }}

      Benchmark results: ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}
    to: team@example.com
```

______________________________________________________________________

## Best Practices

### Fail Fast

```yaml
- name: Quick smoke test
  run: pytest tests/benchmarks/test_compilation.py::test_compilation_with_cache --benchmark-only

- name: Full benchmark suite
  if: success()
  run: pytest tests/benchmarks/ --benchmark-only
```

### Parallel Execution

```yaml
strategy:
  matrix:
    test:
    - tests/benchmarks/test_compilation.py
    - tests/benchmarks/test_cache.py
    - tests/benchmarks/test_resolution.py
parallel: 3
```

### Cache Dependencies

```yaml
- uses: actions/cache@v4
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements.txt') }}
```

### Conditional Runs

```yaml
# Only run on performance-related changes
- name: Check if benchmarks needed
  id: check
  run: |
    if git diff --name-only ${{ github.event.before }} ${{ github.sha }} | grep -E '(injector|graph|cache)'; then
      echo "run=true" >> $GITHUB_OUTPUT
    fi

- name: Run benchmarks
  if: steps.check.outputs.run == 'true'
  run: pytest tests/benchmarks/
```

______________________________________________________________________

## Troubleshooting

### Issue: Flaky Benchmarks

**Solution**: Increase warmup rounds or use `--benchmark-disable-gc`

```bash
pytest tests/benchmarks/ \
  --benchmark-warmup=on \
  --benchmark-warmup-iterations=5 \
  --benchmark-disable-gc
```

### Issue: CI Environment Variance

**Solution**: Use baseline from same CI environment

```yaml
- name: Fetch baseline for CI
  run: |
    python -m scripts.benchmarks.baseline set 1
```

### Issue: Timeout in CI

**Solution**: Run subset of benchmarks or increase timeout

```yaml
timeout-minutes: 60  # Increase from 30

steps:
  # Or run critical benchmarks only
  - run: pytest tests/benchmarks/test_compilation.py --benchmark-only
```

______________________________________________________________________

## See Also

- [Benchmark Guide](benchmarks.md)
- [Resource Limits](resource-limits-tuning.md)
- [Metrics Aggregation](metrics-aggregation.md)
