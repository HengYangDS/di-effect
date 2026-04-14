use sha2::{Sha256, Digest};
use serde_json::Value;

#[cfg(feature = "python")]
use pyo3::prelude::*;

pub fn canonicalize_json(json: &str) -> Result<String, String> {
    let v: Value = serde_json::from_str(json).map_err(|e| e.to_string())?;
    // serde_json::Value uses BTreeMap for objects by default, ensuring sorted keys.
    // We use to_string to get a deterministic JSON representation.
    let canonical = serde_json::to_string(&v).map_err(|e| e.to_string())?;
    let mut hasher = Sha256::new();
    hasher.update(canonical.as_bytes());
    Ok(hex::encode(hasher.finalize()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_canonicalization_stability() {
        let json1 = r#"{"b": 2, "a": 1}"#;
        let json2 = r#"{"a": 1, "b": 2}"#;
        let hash1 = canonicalize_json(json1).unwrap();
        let hash2 = canonicalize_json(json2).unwrap();
        assert_eq!(hash1, hash2);
    }

    #[test]
    fn test_recursive_canonicalization() {
        let json1 = r#"{"x": {"b": 2, "a": 1}, "y": 0}"#;
        let json2 = r#"{"y": 0, "x": {"a": 1, "b": 2}}"#;
        let hash1 = canonicalize_json(json1).unwrap();
        let hash2 = canonicalize_json(json2).unwrap();
        assert_eq!(hash1, hash2);
    }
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
