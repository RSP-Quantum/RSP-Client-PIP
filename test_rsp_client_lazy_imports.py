"""
test_rsp_client_lazy_imports.py
-------------------------------
Subprocess-isolated smoke tests verifying that rsp_client.py runs cleanly in:
  1. Base-only environments (no qiskit, no pytket, no requests)
  2. IBM-only environments (qiskit installed; pytket and requests blocked)
  3. Quantinuum-only environments (pytket installed; qiskit and requests blocked)

Run with either:
    python test_rsp_client_lazy_imports.py
    pytest -v test_rsp_client_lazy_imports.py
"""

import importlib.util
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

PROJECT_DIR = str(Path(__file__).resolve().parent)


def _run_isolated(blocked_packages, script_body: str) -> None:
    prelude = textwrap.dedent(
        f"""
        import sys

        class _ImportBlocker:
            def __init__(self, blocked):
                self.blocked = tuple(blocked)

            def find_spec(self, fullname, path=None, target=None):
                for pkg in self.blocked:
                    if fullname == pkg or fullname.startswith(pkg + "."):
                        raise ModuleNotFoundError(f"Blocked by lazy-import test: {{fullname}}")
                return None

        sys.meta_path.insert(0, _ImportBlocker({list(blocked_packages)!r}))
        sys.path.insert(0, {PROJECT_DIR!r})
        """
    )
    full_script = prelude + "\n" + textwrap.dedent(script_body)
    proc = subprocess.run(
        [sys.executable, "-c", full_script],
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"Isolated test failed (blocked={blocked_packages}):\n"
            f"--- STDOUT ---\n{proc.stdout}\n"
            f"--- STDERR ---\n{proc.stderr}"
        )


class TestRSPClientLazyImports(unittest.TestCase):
    def test_base_only_without_quantum_sdks_or_requests(self):
        """Importing rsp_client and invoking SageMaker with dict payloads needs no SDKs."""
        _run_isolated(
            blocked_packages=["qiskit", "pytket", "requests"],
            script_body="""
            import io
            import json
            import sys
            from rsp_client import RSPClient

            for mod in ("qiskit", "pytket", "requests"):
                assert mod not in sys.modules, f"{mod} was imported eagerly!"

            class _MockSM:
                def invoke_endpoint(self, **kwargs):
                    payload = {
                        "status": "SUCCESS",
                        "diagnostics": {"target_hardware": "ibm_heavy_hex"},
                        "metadata": {"mitigation_level": 1},
                        "optimized_qiskit_qpy": "dummy-qpy",
                    }
                    return {"Body": io.BytesIO(json.dumps(payload).encode("utf-8"))}

            client = RSPClient(endpoint_name="mock-ep", sagemaker_client=_MockSM())
            res = client.compile(
                target={"sparse_dict": {0: 1.0, 3: 1.0}},
                target_hardware="ibm_heavy_hex",
            )
            assert res["status"] == "SUCCESS"

            # Verify clear, actionable ImportErrors when calling missing-SDK paths
            try:
                RSPClient.deserialize_result({"optimized_qiskit_qpy": "dummy"})
                raise AssertionError("Expected ImportError for missing qiskit")
            except ImportError as exc:
                assert "qiskit" in str(exc).lower()

            try:
                RSPClient.deserialize_result({"optimized_circuit_dict": {}})
                raise AssertionError("Expected ImportError for missing pytket")
            except ImportError as exc:
                assert "pytket" in str(exc).lower()

            http_client = RSPClient(base_url="https://example.invalid")
            try:
                http_client.compile(target={"sparse_dict": {0: 1.0}})
                raise AssertionError("Expected ImportError for missing requests")
            except ImportError as exc:
                assert "requests" in str(exc).lower()
            """,
        )

    @unittest.skipUnless(
        importlib.util.find_spec("qiskit") is not None,
        "qiskit not installed in host environment",
    )
    def test_ibm_only_without_pytket(self):
        """IBM workflow (compile, deserialize, metrics, QASM2, spacetime) never loads pytket."""
        _run_isolated(
            blocked_packages=["pytket", "requests"],
            script_body="""
            import base64
            import io
            import json
            import sys
            from qiskit import QuantumCircuit, qpy
            from rsp_client import RSPClient

            qc = QuantumCircuit(2)
            qc.h(0)
            qc.cx(0, 1)

            buf = io.BytesIO()
            qpy.dump(qc, buf)
            b64_qpy = base64.b64encode(buf.getvalue()).decode("utf-8")

            class _MockSM:
                def invoke_endpoint(self, **kwargs):
                    payload = {
                        "status": "SUCCESS",
                        "optimized_qiskit_qpy": b64_qpy,
                        "diagnostics": {
                            "target_hardware": "ibm_nighthawk_r2",
                            "final_layout": {"0": 0, "1": 1},
                        },
                        "metadata": {"mitigation_level": 1},
                    }
                    return {"Body": io.BytesIO(json.dumps(payload).encode("utf-8"))}

            client = RSPClient(endpoint_name="mock-ep", sagemaker_client=_MockSM())
            res = client.compile(qc, target_hardware="ibm_nighthawk_r2")

            out_qc = client.deserialize_result(res)
            assert isinstance(out_qc, QuantumCircuit)

            metrics = client.get_metrics(res, target=qc)
            assert metrics["fidelity_score"] == 1.0, metrics
            assert metrics["2_qubit_gates"] == 1, metrics

            qasm_str = client.to_qasm2(res)
            assert "OPENQASM 2.0;" in qasm_str

            kept, retention = client.post_select_spacetime_counts(
                {"00 0": 90, "11 1": 10},
                {
                    "diagnostics": {
                        "spacetime_verifier": {
                            "spectator_rounds": 1,
                            "expected_symmetry_bits": [],
                        }
                    }
                },
            )
            assert kept == {"00": 90} and retention == 0.9

            # Crossing to Quantinuum from a Qiskit circuit should prompt for pytket-qiskit
            try:
                client.compile(qc, target_hardware="quantinuum_h1")
                raise AssertionError("Expected ImportError for missing pytket-qiskit")
            except ImportError as exc:
                assert "pytket-qiskit" in str(exc).lower()

            assert "pytket" not in sys.modules
            assert "requests" not in sys.modules
            """,
        )

    @unittest.skipUnless(
        importlib.util.find_spec("pytket") is not None,
        "pytket not installed in host environment",
    )
    def test_quantinuum_only_without_qiskit(self):
        """Quantinuum workflow (compile, deserialize, metrics, QEC post-select) never loads qiskit."""
        _run_isolated(
            blocked_packages=["qiskit", "requests"],
            script_body="""
            import io
            import json
            import sys
            from pytket.circuit import Circuit
            from rsp_client import RSPClient

            tk_circ = Circuit(2)
            tk_circ.H(0)
            tk_circ.CX(0, 1)

            class _MockSM:
                def invoke_endpoint(self, **kwargs):
                    payload = {
                        "status": "SUCCESS",
                        "optimized_circuit_dict": tk_circ.to_dict(),
                        "diagnostics": {"target_hardware": "quantinuum_helios"},
                        "metadata": {"mitigation_level": 1},
                    }
                    return {"Body": io.BytesIO(json.dumps(payload).encode("utf-8"))}

            client = RSPClient(endpoint_name="mock-ep", sagemaker_client=_MockSM())
            res = client.compile(tk_circ, target_hardware="quantinuum_helios")

            out_tk = client.deserialize_result(res)
            assert isinstance(out_tk, Circuit)

            # Native PyTKET metrics & statevector fidelity with zero Qiskit dependency
            metrics = client.get_metrics(res, target=tk_circ)
            assert metrics["fidelity_score"] == 1.0, metrics
            assert metrics["2_qubit_gates"] == 1, metrics
            assert metrics["syndrome_measurements"] == 0, metrics

            # Tuple-key post-selection without Qiskit
            qec_circ = Circuit(2)
            c_data = qec_circ.add_c_register("c", 2)
            c_leak = qec_circ.add_c_register("leakage_flag", 1)
            qec_circ.Measure(qec_circ.qubits[0], c_data[0])
            qec_circ.Measure(qec_circ.qubits[1], c_data[1])
            kept, retention = client.post_select_quantinuum_counts(
                {(0, 0, 0): 80, (1, 1, 1): 20},
                {
                    "diagnostics": {
                        "quantinuum_qec": {
                            "leakage_register_name": "leakage_flag",
                        }
                    }
                },
                circuit=qec_circ,
            )
            assert kept == {"00": 80} and retention == 0.8

            # QASM2 export explicitly requires qiskit and should report a clear hint
            try:
                client.to_qasm2(res)
                raise AssertionError("Expected ImportError for missing qiskit")
            except ImportError as exc:
                assert "qiskit" in str(exc).lower()

            assert "qiskit" not in sys.modules
            assert "requests" not in sys.modules
            """,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
