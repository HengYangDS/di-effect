use sha2::{Sha256, Digest};
use serde_json::Value;

#[cfg(feature = "python")]
use pyo3::prelude::*;

pub fn canonicalize_json(json: &str) -> Result<String, String> {
    let v: Value = serde_json::from_str(json).map_err(|e| e.to_string())?;
    // For now, just a simple stable stringification
    let canonical = serde_json::to_string(&v).map_err(|e| e.to_string())?;
    let mut hasher = Sha256::new();
    hasher.update(canonical.as_bytes());
    Ok(hex::encode(hasher.finalize()))
}

#[cfg(feature = "python")]
#[pyfunction]
fn canonicalize_ir(json: String) -> PyResult<String> {
    canonicalize_json(&json).map_err(|e| PyErr::new::<pyo3::exceptions::PyValueError, _>(e))
}

#[cfg(feature = "python")]
#[pymodule]
fn di_effect_ir_canonicalizer(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(canonicalize_ir, m)?)?;
    Ok(())
}
