"""Meta-thinking autonomous self-repair logic.

Responsibility: aggregate repository structural signals and propose compaction/repair.
Usage: call from scripts.maintenance.run_meta_thinking_cycle.
Boundary: depends on di_effect_stdlib and di_effect_tooling.repo.
"""

import json
import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import append_jsonl_mapping
from di_effect_stdlib.config.loaders.files import load_optional_jsonl_mappings
from di_effect_tooling.repo.governance_kernel.pivots import load_governance_kernel_profile

# ============================================================================
# Types and Constants
# ============================================================================

REFLECTIONS_LOG_REL_PATH = Path('var') / 'tools' / 'meta' / 'reflections.jsonl'


# ============================================================================
# Public API
# ============================================================================


def run_reflection_cycle(root: Path) -> dict:
    """Run one meta-thinking reflection cycle and log findings."""
    profile = load_governance_kernel_profile(root)
    subjects = profile.get('subjects') or {}
    if not isinstance(subjects, dict):
        subjects = {}
    
    # 1. Collect compaction signals
    compaction_required = []
    for subject_id, subject in subjects.items():
        if isinstance(subject, dict) and subject.get('compaction_required'):
            compaction_required.append(subject_id)
            
    # 2. Collect architecture boundary violations (simulated for now)
    # In a real scenario, this would call the policy engine results
    violations = []
    
    # 3. Build reflection payload
    reflection = {
        'timestamp': int(time.time()),
        'compaction_required_count': len(compaction_required),
        'compaction_subjects': compaction_required,
        'architecture_violations_count': len(violations),
        'repository_health_score': _calculate_health_score(len(compaction_required), len(violations)),
    }
    
    # 4. Persist reflection
    log_path = root / REFLECTIONS_LOG_REL_PATH
    log_path.parent.mkdir(parents=True, exist_ok=True)
    append_jsonl_mapping(log_path, reflection)
    
    return reflection


# ============================================================================
# Helpers
# ============================================================================


def _calculate_health_score(compaction_count: int, violation_count: int) -> float:
    """Calculate a simple repository health score from structural signals."""
    base = 100.0
    penalty = (compaction_count * 2.0) + (violation_count * 5.0)
    return max(0.0, base - penalty)
