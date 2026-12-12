"""
rsp_client.py
-------------
RSP Quantum — Rosetta Precompiler Python Client SDK (Amazon SageMaker AI Edition).

Multi-platform lazy-import edition: clients only install the quantum SDK for
their target platform (e.g., `qiskit` for IBM, `pytket` for Quantinuum, or
`pytket-qiskit` when bridging between the two).

Supports:
- Pay-As-You-Go & Annual/Enterprise Real-Time Endpoints: Direct private invocation
  of an AWS Marketplace Amazon SageMaker AI Real-Time endpoint (standard <= 60 s,
  or streaming up to 8 min via `stream=True`, up to 25 MB with automatic gzip
  compression), plus optional HTTP mode.
- Annual / Enterprise License Batch Transform: High-volume offline SageMaker Batch
  Transform via `compile_batch()` (up to 100 MB / 60 min inside the buyer's AWS
  account; requires an Annual / Enterprise AWS Marketplace license).
- Enterprise Standalone Classical Pre-Solver & Pre-QPU Triage (Enterprise License):
  Server-side classical evaluation and QPU routing via `presolve()`,
  `presolve_hamiltonian()`, `presolve_marginals()`, and `presolve_or_compile()`.
- Automatic 24-hour (or configurable TTL / on-demand) local caching of daily
  hardware calibration snapshots (coupling_map, t1, t2, basis_gates, edge_errors,
  readout_error, and Quantinuum 2Q fidelity), isolated per (target_hardware, backend).
- IBM Heavy-Hex (ibm_heavy_hex), IBM Nighthawk (ibm_nighthawk_r2, ibm_nighthawk_r3),
  and Quantinuum H1 / H2 / Helios (quantinuum_h1, quantinuum_h2, quantinuum_helios)
  with strict lossless precision preservation at epsilon <= 0.0 and Helios hardware
  angle-floor telemetry.
- Server-Side Verification, Mitigation, QED & Distance-3 QEC (Annual / Enterprise):
  * IBM: Spacetime Verification & Spectator Telemetry and Clifford Doping via
    `compile_with_verification()`, `post_select_spacetime_counts()`, and
    `recombine_qpd_expectation()`.
  * Quantinuum QED/Suppression: QCCD Leakage Detection/Heralding, All-to-All
    Stabilizer Checks, [[k+2, k, 2]] Iceberg QED, and Idle-Data DD via
    `compile_with_verification()` and `post_select_quantinuum_counts()`.
  * Quantinuum Distance-3 Steane QEC: [[7, 1, 3]] Steane Fault-Tolerant QEC,
    server-side offline decoding, and Logical Clifford Doping via
    `compile_with_verification()`, `decode_steane_counts()`,
    `allocate_steane_shots()`, `expectation_from_steane_decoded()`, and
    `recombine_qpd_expectation()`.
- Direct client-side submission to Quantinuum, IBM Quantum, Amazon Braket, or
  Q-CTRL Fire Opal (both IBM Quantum Functions `q-ctrl/performance-management`
  and standalone `fireopal` SDK).
"""

from __future__ import annotations

import base64
import codecs
import gzip
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    List,
    Optional,
    Sequence,
    Tuple,
    Union,
)
from urllib.parse import urlparse

import numpy as np

if TYPE_CHECKING:
    from pytket.circuit import Circuit
    from qiskit import QuantumCircuit


SAGEMAKER_REALTIME_SAFE_BYTES = 24 * 1024 * 1024  # Margin below AWS 25 MB hard cap
SAGEMAKER_GZIP_THRESHOLD_BYTES = 64 * 1024        # Auto-gzip payloads > 64 KB
SAGEMAKER_STREAM_READ_TIMEOUT_S = 500             # Covers AWS 8-min (480 s) stream window

_ANCILLARY_CREG_PREFIXES = (
    "syndrome",
    "symmetry_syndrome",
    "spectator_traces",
    "leakage_flag",
    "qec_syndrome",
    "iceberg_syndrome",
    "steane_prep",
    "steane_syn",
    "steane_flag",
)


# =============================================================================
# LAZY DEPENDENCY LOADERS & ZERO-IMPORT TYPE GUARDS
# =============================================================================

def _require_qiskit() -> Tuple[Any, Any, Any]:
    try:
        from qiskit import ClassicalRegister, QuantumCircuit, qpy
        return QuantumCircuit, ClassicalRegister, qpy
    except ImportError as exc:
        raise ImportError(
            "qiskit is required for IBM / Qiskit circuit operations. "
            "Install it with: pip install 'rsp-quantum[ibm]' (or pip install qiskit)"
        ) from exc


def _require_qiskit_qasm2() -> Any:
    try:
        from qiskit import qasm2
        return qasm2
    except ImportError as exc:
        raise ImportError(
            "qiskit (with qasm2 support) is required for OpenQASM 2 export. "
            "Install it with: pip install 'rsp-quantum[ibm]' (or pip install qiskit)"
        ) from exc


def _require_pytket() -> Tuple[Any, Any]:
    try:
        from pytket.circuit import Circuit, OpType
        return Circuit, OpType
    except ImportError as exc:
        raise ImportError(
            "pytket is required for Quantinuum / PyTKET circuit operations. "
            "Install it with: pip install 'rsp-quantum[quantinuum]' (or pip install pytket)"
        ) from exc


def _require_pytket_qiskit() -> Tuple[Any, Any]:
    try:
        from pytket.extensions.qiskit import qiskit_to_tk, tk_to_qiskit
        return qiskit_to_tk, tk_to_qiskit
    except ImportError as exc:
        raise ImportError(
            "pytket-qiskit is required to convert between Qiskit and PyTKET circuits. "
            "Install it with: pip install 'rsp-quantum[all]' (or pip install pytket-qiskit)"
        ) from exc


def _require_requests() -> Any:
    try:
        import requests
        return requests
    except ImportError as exc:
        raise ImportError(
            "requests is required for HTTP transport and remote calibration URLs. "
            "Install it with: pip install 'rsp-quantum[http]' (or pip install requests)"
        ) from exc


def _is_qiskit_circuit(obj: Any) -> bool:
    """Checks isinstance(obj, QuantumCircuit) without importing qiskit."""
    for mod_name in ("qiskit", "qiskit.circuit"):
        mod = sys.modules.get(mod_name)
        if mod is not None:
            qc_cls = getattr(mod, "QuantumCircuit", None)
            if qc_cls is not None:
                return isinstance(obj, qc_cls)
    return False


def _is_pytket_circuit(obj: Any) -> bool:
    """Checks isinstance(obj, pytket.circuit.Circuit) without importing pytket."""
    for mod_name in ("pytket.circuit", "pytket"):
        mod = sys.modules.get(mod_name)
        if mod is not None:
            circ_cls = getattr(mod, "Circuit", None)
            if circ_cls is not None:
                return isinstance(obj, circ_cls)
    return False


class ComplexEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, complex):
            return [obj.real, obj.imag]
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


class DailyCalibrationCache:
    """
    Caches hardware calibration JSON on disk and in memory for 24 hours (default)
    so clients get daily calibration updates without redeploying SageMaker.
    Cache entries are keyed by (target_hardware, backend_name) so switching
    target hardware or backends immediately triggers fresh extraction.
    """

    def __init__(
        self,
        calibration_url: Optional[str] = None,
        cache_path: Optional[Union[str, Path]] = None,
        ttl_seconds: int = 86400,
    ):
        self.calibration_url = calibration_url
        self.ttl_seconds = int(ttl_seconds)
        default_dir = Path.home() / ".rsp_quantum"
        self.cache_path = (
            Path(cache_path)
            if cache_path is not None
            else default_dir / "calibration_cache.json"
        )
        self._memory_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}

    def _read_disk_cache(self) -> Dict[str, Any]:
        if not self.cache_path.exists():
            return {}
        try:
            with self.cache_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _write_disk_cache(self, store: Dict[str, Any]) -> None:
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with self.cache_path.open("w", encoding="utf-8") as f:
                json.dump(store, f, indent=2)
        except Exception:
            pass

    def _get_cached(self, key: str) -> Optional[Dict[str, Any]]:
        now = time.time()
        if key in self._memory_cache:
            ts, payload = self._memory_cache[key]
            if (now - ts) < self.ttl_seconds:
                return payload

        store = self._read_disk_cache()
        entry = store.get(key)
        if (
            isinstance(entry, dict)
            and (now - float(entry.get("fetched_at", 0))) < self.ttl_seconds
        ):
            payload = entry.get("data")
            if isinstance(payload, dict):
                self._memory_cache[key] = (float(entry["fetched_at"]), payload)
                return payload
        return None

    def _put_cached(self, key: str, data: Dict[str, Any]) -> None:
        now = time.time()
        self._memory_cache[key] = (now, data)
        store = self._read_disk_cache()
        store[key] = {"fetched_at": now, "data": data}
        self._write_disk_cache(store)

    def invalidate(self, target_hardware: Optional[str] = None) -> None:
        if target_hardware is None:
            self._memory_cache.clear()
            if self.cache_path.exists():
                self._write_disk_cache({})
            return

        prefix = f"{target_hardware}:"
        for key in list(self._memory_cache.keys()):
            if key.startswith(prefix):
                self._memory_cache.pop(key, None)

        store = self._read_disk_cache()
        if store:
            filtered = {k: v for k, v in store.items() if not k.startswith(prefix)}
            if len(filtered) != len(store):
                self._write_disk_cache(filtered)

    @staticmethod
    def extract_from_backend(backend: Any) -> Optional[Dict[str, Any]]:
        """
        Extracts daily calibration data from a local Qiskit BackendV2/V1
        or Quantinuum backend object so credentials remain strictly client-side.
        """
        cal: Dict[str, Any] = {}

        # 1. Coupling map (IBM Qiskit BackendV2 / BackendV1)
        try:
            cmap = getattr(backend, "coupling_map", None)
            if cmap is None and hasattr(backend, "configuration"):
                cfg = backend.configuration()
                cmap = getattr(cfg, "coupling_map", None)
            if cmap is not None:
                edges = cmap.get_edges() if hasattr(cmap, "get_edges") else cmap
                if edges:
                    cal["coupling_map"] = [[int(u), int(v)] for u, v in edges]
        except Exception:
            pass

        # 2. Native basis gates
        try:
            op_names = getattr(backend, "operation_names", None)
            if not op_names and hasattr(backend, "configuration"):
                cfg = backend.configuration()
                op_names = getattr(cfg, "basis_gates", None)
            if op_names:
                cal["basis_gates"] = [str(g) for g in op_names]
        except Exception:
            pass

        # 3. T1 / T2 qubit coherence times in seconds, 2Q edge errors & readout errors
        t1_map: Dict[str, float] = {}
        t2_map: Dict[str, float] = {}
        edge_errors: Dict[str, float] = {}
        readout_error: Dict[str, float] = {}
        try:
            target = getattr(backend, "target", None)
            q_props = (
                getattr(target, "qubit_properties", None)
                if target is not None
                else None
            )
            if q_props:
                for idx, qp in enumerate(q_props):
                    if qp is None:
                        continue
                    if getattr(qp, "t1", None) is not None:
                        t1_map[str(idx)] = float(qp.t1)
                    if getattr(qp, "t2", None) is not None:
                        t2_map[str(idx)] = float(qp.t2)

            if target is not None:
                for gate_name in ("cz", "ecr", "rzz", "cx"):
                    if gate_name in target:
                        gate_props = target[gate_name]
                        if isinstance(gate_props, dict):
                            for qargs, iprop in gate_props.items():
                                if (
                                    isinstance(qargs, tuple)
                                    and len(qargs) == 2
                                    and iprop is not None
                                    and getattr(iprop, "error", None) is not None
                                ):
                                    edge_key = f"{int(qargs[0])}-{int(qargs[1])}"
                                    err = float(iprop.error)
                                    if (
                                        edge_key not in edge_errors
                                        or err < edge_errors[edge_key]
                                    ):
                                        edge_errors[edge_key] = err

                if "measure" in target:
                    meas_props = target["measure"]
                    if isinstance(meas_props, dict):
                        for qargs, iprop in meas_props.items():
                            if (
                                isinstance(qargs, tuple)
                                and len(qargs) == 1
                                and iprop is not None
                                and getattr(iprop, "error", None) is not None
                            ):
                                readout_error[str(int(qargs[0]))] = float(iprop.error)
        except Exception:
            pass

        # Fallback: Qiskit BackendV1 properties()
        need_t1 = not t1_map
        need_t2 = not t2_map
        need_ro = not readout_error
        if (need_t1 or need_t2 or need_ro) and hasattr(backend, "properties"):
            try:
                props = backend.properties()
                if props is not None and hasattr(props, "qubits"):
                    for idx in range(len(props.qubits)):
                        if need_t1:
                            try:
                                t1_val = props.t1(idx)
                                if t1_val is not None:
                                    t1_map[str(idx)] = float(t1_val)
                            except Exception:
                                pass
                        if need_t2:
                            try:
                                t2_val = props.t2(idx)
                                if t2_val is not None:
                                    t2_map[str(idx)] = float(t2_val)
                            except Exception:
                                pass
                        if need_ro:
                            try:
                                ro_val = props.readout_error(idx)
                                if ro_val is not None:
                                    readout_error[str(idx)] = float(ro_val)
                            except Exception:
                                pass
            except Exception:
                pass

        if t1_map:
            cal["t1"] = t1_map
        if t2_map:
            cal["t2"] = t2_map
        if edge_errors:
            cal["edge_errors"] = edge_errors
        if readout_error:
            cal["readout_error"] = readout_error

        # 4. Quantinuum 2Q gate fidelity (H1 / H2 / Helios via backend_info.misc)
        try:
            if hasattr(backend, "backend_info") and backend.backend_info is not None:
                misc = getattr(backend.backend_info, "misc", None) or {}
                if "two_qubit_error_rate" in misc:
                    cal["two_qubit_error_rate"] = float(misc["two_qubit_error_rate"])
                elif "zzphase_fidelity" in misc:
                    cal["zzphase_fidelity"] = float(misc["zzphase_fidelity"])
        except Exception:
            pass

        return cal if cal else None

    def get(
        self,
        target_hardware: str,
        backend: Optional[Any] = None,
        force_refresh: bool = False,
    ) -> Optional[Dict[str, Any]]:
        backend_name = getattr(backend, "name", None)
        if callable(backend_name):
            backend_name = backend_name()
        cache_key = f"{target_hardware}:{backend_name or 'default'}"

        if not force_refresh:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached

        if backend is not None:
            extracted = self.extract_from_backend(backend)
            if extracted:
                self._put_cached(cache_key, extracted)
                return extracted

        if self.calibration_url:
            requests = _require_requests()
            try:
                resp = requests.get(self.calibration_url, timeout=10)
                if resp.status_code == 200:
                    feed = resp.json()
                    if isinstance(feed, dict):
                        selected = (
                            feed.get(target_hardware)
                            if isinstance(feed.get(target_hardware), dict)
                            else feed
                        )
                        self._put_cached(cache_key, selected)
                        return selected
            except Exception:
                store = self._read_disk_cache()
                stale = store.get(cache_key, {}).get("data")
                if isinstance(stale, dict):
                    return stale

        return None


class VirtualSwapOptimizer:
    @staticmethod
    def strip_terminal_swaps(qc: QuantumCircuit) -> Tuple[QuantumCircuit, List[int]]:
        from qiskit.circuit.controlflow import ControlFlowOp

        virtual_mapping = list(range(qc.num_qubits))
        new_data, touched_qubits = [], set()
        for inst in reversed(qc.data):
            op = inst.operation
            if isinstance(op, ControlFlowOp):
                new_data.append(inst)
                for q in inst.qubits:
                    touched_qubits.add(qc.find_bit(q).index)
                continue
            qargs = [qc.find_bit(q).index for q in inst.qubits]
            if op.name == "swap" and not any(q in touched_qubits for q in qargs):
                virtual_mapping[qargs[0]], virtual_mapping[qargs[1]] = (
                    virtual_mapping[qargs[1]],
                    virtual_mapping[qargs[0]],
                )
            else:
                if op.name not in ["measure", "barrier"]:
                    for q in qargs:
                        touched_qubits.add(q)
                new_data.append(inst)

        optimized_qc = qc.copy_empty_like()
        optimized_qc.name = f"{qc.name}_virtualized" if qc.name else "virtualized_circ"

        for inst in reversed(new_data):
            m_q = [optimized_qc.qubits[qc.find_bit(q).index] for q in inst.qubits]
            m_c = [optimized_qc.clbits[qc.find_bit(c).index] for c in inst.clbits]
            optimized_qc.append(inst.operation, m_q, m_c)

        return optimized_qc, virtual_mapping


class RSPDataEncoder:
    def __init__(self, client: RSPClient):
        self.client = client

    def auto_encode(
        self,
        data: Union[np.ndarray, List, Dict],
        target_hardware: str = "ibm_heavy_hex",
        k_cs: int = 15,
        epsilon: float = 0.01,
        base_pass: str = "double",
        routing_pass: str = "double",
        pec_samples: int = 100,
        max_operator_error: Optional[float] = None,
        max_gamma: Optional[float] = None,
        max_doped_gates: Optional[int] = None,
        compact_ensemble: bool = True,
        enforce_hw_angle_floor: bool = False,
        calibration: Optional[Dict[str, Any]] = None,
        backend: Optional[Any] = None,
        force_refresh_calibration: bool = False,
        verify_digest: bool = False,
        stream: bool = False,
        allow_experimental_mitigation: bool = False,
    ) -> Dict[str, Any]:
        if isinstance(data, list):
            data = np.array(data)
        if isinstance(data, np.ndarray):
            data = data.flatten()
            norm = np.linalg.norm(data)
            if norm == 0:
                raise ValueError("Cannot encode a zero-state.")
            sparse_coords = {
                int(i): complex(val)
                for i, val in enumerate(data / norm)
                if not np.isclose(val, 0.0, atol=1e-8)
            }
            return self.client.compile(
                target={"sparse_dict": sparse_coords},
                target_hardware=target_hardware,
                k_cs=k_cs,
                epsilon=epsilon,
                base_pass=base_pass,
                routing_pass=routing_pass,
                pec_samples=pec_samples,
                max_operator_error=max_operator_error,
                max_gamma=max_gamma,
                max_doped_gates=max_doped_gates,
                compact_ensemble=compact_ensemble,
                enforce_hw_angle_floor=enforce_hw_angle_floor,
                calibration=calibration,
                backend=backend,
                force_refresh_calibration=force_refresh_calibration,
                verify_digest=verify_digest,
                stream=stream,
                allow_experimental_mitigation=allow_experimental_mitigation,
            )
        elif isinstance(data, dict):
            norm = np.sqrt(sum(abs(v) ** 2 for v in data.values()))
            if norm == 0:
                raise ValueError("Cannot encode a zero-state.")
            normalized_state = {
                int(k): complex(v) / norm
                for k, v in data.items()
                if not np.isclose(v, 0.0, atol=1e-8)
            }
            return self.client.compile(
                target={"sparse_dict": normalized_state},
                target_hardware=target_hardware,
                k_cs=k_cs,
                epsilon=epsilon,
                base_pass=base_pass,
                routing_pass=routing_pass,
                pec_samples=pec_samples,
                max_operator_error=max_operator_error,
                max_gamma=max_gamma,
                max_doped_gates=max_doped_gates,
                compact_ensemble=compact_ensemble,
                enforce_hw_angle_floor=enforce_hw_angle_floor,
                calibration=calibration,
                backend=backend,
                force_refresh_calibration=force_refresh_calibration,
                verify_digest=verify_digest,
                stream=stream,
                allow_experimental_mitigation=allow_experimental_mitigation,
            )
        raise ValueError("Unsupported data type.")


class ISAComplianceWrapper:
    @staticmethod
    def apply_final_isa(
        circuit: QuantumCircuit,
        backend: Any,
        optimization_level: int = 1,
        append_measurements: bool = True,
        scope_to_active_qubits: bool = True,
        preserve_spacetime_lock: bool = False,
        fallback_layout: Optional[Dict[str, int]] = None,
    ) -> QuantumCircuit:
        _, ClassicalRegister, _ = _require_qiskit()

        original_layout = getattr(circuit, "_layout", None) or getattr(
            circuit, "layout", None
        )
        is_mock_backend = not hasattr(backend, "target")

        if is_mock_backend:
            isa_circuit = circuit.copy()
            isa_circuit._layout = original_layout
        else:
            from qiskit.transpiler.preset_passmanagers import (
                generate_preset_pass_manager,
            )

            if preserve_spacetime_lock:
                isa_circuit = generate_preset_pass_manager(
                    backend=backend,
                    optimization_level=0,
                    layout_method="trivial",
                    routing_method="none",
                ).run(circuit)
                isa_circuit._layout = original_layout
            else:
                isa_circuit = generate_preset_pass_manager(
                    backend=backend,
                    optimization_level=optimization_level,
                ).run(circuit)

        if fallback_layout:
            isa_circuit._rsp_final_layout = {
                int(k): int(v) for k, v in fallback_layout.items()
            }

        if not append_measurements:
            return isa_circuit

        scoped_circuit = isa_circuit.copy()
        has_logical_meas = any(
            inst.operation.name == "measure"
            and inst.clbits
            and not any(
                reg.name.startswith(_ANCILLARY_CREG_PREFIXES)
                for reg, _ in scoped_circuit.find_bit(inst.clbits[0]).registers
            )
            for inst in scoped_circuit.data
        )

        if not has_logical_meas:
            if scope_to_active_qubits and fallback_layout:
                n_logical = len(fallback_layout)
                final_creg = ClassicalRegister(n_logical, name="final_meas")
                scoped_circuit.add_register(final_creg)

                active_mapping = []
                for l_idx in range(n_logical):
                    p_idx = int(
                        fallback_layout.get(
                            str(l_idx), fallback_layout.get(l_idx, l_idx)
                        )
                    )
                    scoped_circuit.measure(
                        scoped_circuit.qubits[p_idx], final_creg[l_idx]
                    )
                    active_mapping.append(p_idx)
                scoped_circuit._active_mapping = active_mapping

            elif scope_to_active_qubits:
                active_qubits = set()
                for instruction in scoped_circuit.data:
                    if instruction.operation.name not in [
                        "measure",
                        "barrier",
                        "delay",
                        "reset",
                        "id",
                    ]:
                        for q in instruction.qubits:
                            active_qubits.add(scoped_circuit.find_bit(q).index)
                sorted_active = (
                    sorted(list(active_qubits))
                    if active_qubits
                    else list(range(scoped_circuit.num_qubits))
                )

                final_creg = ClassicalRegister(len(sorted_active), name="final_meas")
                scoped_circuit.add_register(final_creg)
                for clbit_idx, q_idx in enumerate(sorted_active):
                    scoped_circuit.measure(
                        scoped_circuit.qubits[q_idx], final_creg[clbit_idx]
                    )
                scoped_circuit._active_mapping = sorted_active
            else:
                scoped_circuit.measure_all()

        if fallback_layout:
            scoped_circuit._rsp_final_layout = {
                int(k): int(v) for k, v in fallback_layout.items()
            }

        return scoped_circuit


class RSPClient:
    """
    Client SDK for RSP Quantum — Rosetta Precompiler.
    """

    EXPERIMENTAL_ROUTING_PASSES = frozenset(
        {"doped_clifford", "spacetime_qec", "doped_clifford_spacetime"}
    )

    def __init__(
        self,
        endpoint_name: Optional[str] = None,
        region_name: str = "us-west-1",
        aws_profile: Optional[str] = None,
        sagemaker_client: Optional[Any] = None,
        calibration_url: Optional[str] = None,
        calibration_cache_path: Optional[Union[str, Path]] = None,
        calibration_ttl_seconds: int = 86400,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        self.endpoint_name = endpoint_name or os.getenv("RSP_SAGEMAKER_ENDPOINT")
        self.region_name = region_name
        self.aws_profile = aws_profile
        self.base_url = base_url
        self.headers = {"Content-Type": "application/json"}
        if api_key:
            self.headers["x-api-key"] = api_key

        self._sm_runtime = sagemaker_client
        if self.endpoint_name:
            self.transport = "sagemaker"
            if self._sm_runtime is None:
                self._sm_runtime = self._boto3_client("sagemaker-runtime")
        elif self.base_url:
            self.transport = "http"
        else:
            self.transport = "sagemaker_batch_only"

        self.calibration_cache = DailyCalibrationCache(
            calibration_url=calibration_url,
            cache_path=calibration_cache_path,
            ttl_seconds=calibration_ttl_seconds,
        )
        self.encoder = RSPDataEncoder(self)

    @staticmethod
    def _is_quantinuum_target(target_hardware: Optional[str]) -> bool:
        hw_lower = (target_hardware or "").strip().lower()
        return hw_lower.startswith("quantinuum") or hw_lower in (
            "h1",
            "h2",
            "helios",
            "helios-1",
        )

    @classmethod
    def _validate_routing_pass(
        cls,
        routing_pass: str,
        allow_experimental_mitigation: bool = False,
    ) -> None:
        if (
            routing_pass in cls.EXPERIMENTAL_ROUTING_PASSES
            and not allow_experimental_mitigation
        ):
            raise ValueError(
                f"routing_pass='{routing_pass}' is disabled by default. "
                "Use routing_pass='single' or 'double' with "
                "`compile_with_verification(...)`, or pass "
                "allow_experimental_mitigation=True on Enterprise deployments."
            )

    @staticmethod
    def _build_logical_coupling_map(circuit: QuantumCircuit) -> List[List[int]]:
        from qiskit.circuit.controlflow import ControlFlowOp

        n = circuit.num_qubits
        if n <= 1:
            return []

        edges = {(i, i + 1) for i in range(n - 1)}

        work = circuit
        for _ in range(3):
            has_composite = any(
                len(inst.qubits) > 2
                and not isinstance(inst.operation, ControlFlowOp)
                for inst in work.data
            )
            if not has_composite:
                break
            try:
                work = work.decompose()
            except Exception:
                break

        for inst in work.data:
            op = inst.operation
            if isinstance(op, ControlFlowOp) or op.name in ("barrier", "delay"):
                continue
            if len(inst.qubits) == 2:
                u = work.find_bit(inst.qubits[0]).index
                v = work.find_bit(inst.qubits[1]).index
                if u != v:
                    edges.add((min(u, v), max(u, v)))

        sym_edges: List[List[int]] = []
        for u, v in sorted(edges):
            sym_edges.append([u, v])
            sym_edges.append([v, u])
        return sym_edges

    def refresh_calibration(
        self,
        target_hardware: str,
        backend: Optional[Any] = None,
    ) -> Optional[Dict[str, Any]]:
        return self.calibration_cache.get(
            target_hardware=target_hardware,
            backend=backend,
            force_refresh=True,
        )

    def clear_calibration_cache(
        self, target_hardware: Optional[str] = None
    ) -> None:
        self.calibration_cache.invalidate(target_hardware=target_hardware)

    def _boto3_client(self, service_name: str) -> Any:
        try:
            import boto3
            from botocore.config import Config
        except ImportError as exc:
            raise ImportError(
                "boto3 is required for Amazon SageMaker AI endpoints and Batch Transform. "
                "Install it with: pip install boto3"
            ) from exc

        session = boto3.Session(
            profile_name=self.aws_profile,
            region_name=self.region_name,
        )
        if service_name == "sagemaker-runtime":
            cfg = Config(
                read_timeout=SAGEMAKER_STREAM_READ_TIMEOUT_S,
                connect_timeout=15,
                retries={"max_attempts": 1},
            )
            return session.client(service_name, config=cfg)

        return session.client(service_name)

    @staticmethod
    def _serialize_qpy(circuits: Union[QuantumCircuit, Sequence[QuantumCircuit]]) -> str:
        _, _, qpy = _require_qiskit()
        buf = io.BytesIO()
        qpy.dump(circuits, buf)
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    @staticmethod
    def _deserialize_qpy(b64_qpy: str) -> List[QuantumCircuit]:
        _, _, qpy = _require_qiskit()
        return list(qpy.load(io.BytesIO(base64.b64decode(b64_qpy))))

    @staticmethod
    def _compute_output_sha256(compile_result: Dict[str, Any]) -> Optional[str]:
        if "optimized_qiskit_qpy" in compile_result:
            raw = compile_result["optimized_qiskit_qpy"]
        elif "optimized_circuit_dicts" in compile_result:
            raw = json.dumps(
                compile_result["optimized_circuit_dicts"],
                sort_keys=True,
                separators=(",", ":"),
            )
        elif "optimized_circuit_dict" in compile_result:
            raw = json.dumps(
                compile_result["optimized_circuit_dict"],
                sort_keys=True,
                separators=(",", ":"),
            )
        else:
            return None
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _hydrate_qpd_ensemble(
        base_circuit: QuantumCircuit,
        manifest: Dict[str, Any],
    ) -> List[QuantumCircuit]:
        """Hydrates legacy v1 compact QPD manifests returned by Enterprise legacy paths."""
        from qiskit.circuit.library import IGate, RZGate, SGate, SdgGate, ZGate

        use_isa = bool(manifest.get("use_isa_gates", True))
        basis = (
            [None, RZGate(np.pi / 2.0), RZGate(np.pi), RZGate(-np.pi / 2.0)]
            if use_isa
            else [IGate(), SGate(), ZGate(), SdgGate()]
        )
        site_indices = manifest.get("patch_site_indices", [])
        site_pos = {int(op_idx): col for col, op_idx in enumerate(site_indices)}
        base_layout = getattr(base_circuit, "_layout", None)

        ensemble: List[QuantumCircuit] = []
        for kernel_row in manifest.get("kernel_ops", []):
            qc = base_circuit.copy_empty_like()
            for inst_idx, inst in enumerate(base_circuit.data):
                mq = [qc.qubits[base_circuit.find_bit(q).index] for q in inst.qubits]
                mc = [qc.clbits[base_circuit.find_bit(c).index] for c in inst.clbits]
                if inst_idx in site_pos:
                    gate = basis[int(kernel_row[site_pos[inst_idx]])]
                    if gate is not None:
                        qc.append(gate, mq)
                else:
                    qc.append(inst.operation, mq, mc)
            if base_layout is not None:
                qc._layout = base_layout
            ensemble.append(qc)
        return ensemble

    @classmethod
    def deserialize_result(
        cls,
        compile_result: Dict[str, Any],
        hydrate_ensemble: bool = True,
    ) -> Union[Circuit, List[Circuit], QuantumCircuit, List[QuantumCircuit]]:
        """
        Converts a compile(), compile_with_verification(), or compile_batch()
        response into a native PyTKET Circuit / List[Circuit] (Quantinuum) or
        Qiskit QuantumCircuit / List[QuantumCircuit] (IBM).
        """
        if "optimized_circuit_dicts" in compile_result:
            Circuit, _ = _require_pytket()
            return [Circuit.from_dict(d) for d in compile_result["optimized_circuit_dicts"]]
        if "optimized_circuit_dict" in compile_result:
            Circuit, _ = _require_pytket()
            return Circuit.from_dict(compile_result["optimized_circuit_dict"])
        if "optimized_qiskit_qpy" in compile_result:
            circuits = cls._deserialize_qpy(compile_result["optimized_qiskit_qpy"])
            metadata = compile_result.get("metadata") or {}
            manifest = metadata.get("qpd_patch_manifest")
            if (
                hydrate_ensemble
                and isinstance(manifest, dict)
                and int(manifest.get("version", 1)) == 1
                and not manifest.get("hydrated", False)
                and len(circuits) == 1
            ):
                return cls._hydrate_qpd_ensemble(circuits[0], manifest)
            return circuits[0] if len(circuits) == 1 else circuits
        raise ValueError(
            "compile_result missing optimized_circuit_dict, optimized_circuit_dicts, "
            "or optimized_qiskit_qpy."
        )

    # =========================================================================
    # ENTERPRISE STANDALONE CLASSICAL PRE-SOLVER (SERVER-SIDE)
    # =========================================================================

    def _build_presolve_circuit_fields(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        target_hardware: Optional[str] = None,
    ) -> Dict[str, Any]:
        fields: Dict[str, Any] = {}
        if target_hardware is not None:
            fields["target_hardware"] = target_hardware
        is_quantinuum = self._is_quantinuum_target(target_hardware)

        if isinstance(target, dict):
            fields["circuit_dict"] = target
        elif _is_qiskit_circuit(target):
            if is_quantinuum:
                qiskit_to_tk, _ = _require_pytket_qiskit()
                fields["circuit_dict"] = qiskit_to_tk(target).to_dict()
            else:
                fields["qiskit_qpy"] = self._serialize_qpy(target)
        elif hasattr(target, "to_dict"):
            fields["circuit_dict"] = target.to_dict()
        else:
            raise ValueError(
                "Pre-Solver expects a Qiskit QuantumCircuit, PyTKET Circuit, or circuit_dict."
            )
        return fields

    @staticmethod
    def _serialize_pauli_spec(spec: Any) -> Any:
        if isinstance(spec, str):
            return spec
        if isinstance(spec, dict):
            return {str(int(k)): str(v) for k, v in spec.items()}
        if isinstance(spec, (list, tuple)):
            return [
                [
                    (
                        str(t)
                        if isinstance(t, str)
                        else {str(int(k)): str(v) for k, v in t.items()}
                    ),
                    float(w),
                ]
                for t, w in spec
            ]
        raise ValueError(f"Unsupported observable specification: {spec!r}")

    def presolve(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        observables: Sequence[Any],
        target_hardware: str = "ibm_nighthawk_r2",
        policy: str = "certified_balanced",
        output_full_solution: bool = True,
        include_marginals: bool = False,
        marginal_qubits: Optional[Sequence[int]] = None,
        job_id: Optional[str] = None,
        estimated_shots: Optional[int] = None,
        max_total_seconds: Optional[float] = None,
        presolve_kwargs: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        Invokes the server-side Enterprise Standalone Classical Pre-Solver
        (`action='presolve'`) inside your private Amazon SageMaker AI container.
        """
        payload: Dict[str, Any] = {
            "action": "presolve",
            **self._build_presolve_circuit_fields(target, target_hardware),
            "presolve_policy": policy,
            "observables": [self._serialize_pauli_spec(o) for o in observables],
            "output_full_solution": bool(output_full_solution),
            "include_marginals": bool(include_marginals),
        }
        if marginal_qubits is not None:
            payload["marginal_qubits"] = [int(q) for q in marginal_qubits]
        if job_id is not None:
            payload["job_id"] = str(job_id)
        if estimated_shots is not None:
            payload["estimated_shots"] = int(estimated_shots)
        if max_total_seconds is not None:
            payload["max_total_seconds"] = float(max_total_seconds)
        if presolve_kwargs:
            payload["presolve_kwargs"] = dict(presolve_kwargs)
        return self._invoke(payload, stream=stream)

    def presolve_hamiltonian(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        terms: Sequence[Tuple[Union[str, Dict[int, str]], float]],
        target_hardware: str = "ibm_nighthawk_r2",
        policy: str = "certified_balanced",
        mode: str = "combined",
        output_full_solution: bool = True,
        job_id: Optional[str] = None,
        estimated_shots: Optional[int] = None,
        max_total_seconds: Optional[float] = None,
        presolve_kwargs: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        Solves a weighted Pauli Hamiltonian H = sum_i w_i P_i server-side via
        the Enterprise Pre-Solver (`action='presolve_hamiltonian'`).
        """
        payload: Dict[str, Any] = {
            "action": "presolve_hamiltonian",
            **self._build_presolve_circuit_fields(target, target_hardware),
            "presolve_policy": policy,
            "hamiltonian_terms": self._serialize_pauli_spec(list(terms)),
            "hamiltonian_mode": mode,
            "output_full_solution": bool(output_full_solution),
        }
        if job_id is not None:
            payload["job_id"] = str(job_id)
        if estimated_shots is not None:
            payload["estimated_shots"] = int(estimated_shots)
        if max_total_seconds is not None:
            payload["max_total_seconds"] = float(max_total_seconds)
        if presolve_kwargs:
            payload["presolve_kwargs"] = dict(presolve_kwargs)
        return self._invoke(payload, stream=stream)

    def presolve_marginals(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        qubits: Optional[Sequence[int]] = None,
        target_hardware: str = "ibm_nighthawk_r2",
        policy: str = "certified_balanced",
        job_id: Optional[str] = None,
        estimated_shots: Optional[int] = None,
        max_total_seconds: Optional[float] = None,
        presolve_kwargs: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        Computes single-qubit measurement probability marginals P(q=0), P(q=1)
        server-side via the Enterprise Pre-Solver (`action='presolve_marginals'`).
        """
        payload: Dict[str, Any] = {
            "action": "presolve_marginals",
            **self._build_presolve_circuit_fields(target, target_hardware),
            "presolve_policy": policy,
        }
        if qubits is not None:
            payload["marginal_qubits"] = [int(q) for q in qubits]
        if job_id is not None:
            payload["job_id"] = str(job_id)
        if estimated_shots is not None:
            payload["estimated_shots"] = int(estimated_shots)
        if max_total_seconds is not None:
            payload["max_total_seconds"] = float(max_total_seconds)
        if presolve_kwargs:
            payload["presolve_kwargs"] = dict(presolve_kwargs)
        return self._invoke(payload, stream=stream)

    def presolve_or_compile(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        observables: Sequence[Any],
        target_hardware: str = "ibm_nighthawk_r2",
        policy: str = "certified_balanced",
        output_full_solution: bool = True,
        include_marginals: bool = False,
        marginal_qubits: Optional[Sequence[int]] = None,
        job_id: Optional[str] = None,
        estimated_shots: Optional[int] = None,
        max_total_seconds: Optional[float] = None,
        presolve_kwargs: Optional[Dict[str, Any]] = None,
        stream: bool = False,
        use_verification: bool = False,
        **compile_kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Enterprise pre-solving gate:
          - If solved classically (and not in shadow_audit mode), returns the
            full classical solution immediately with zero compilation or QPU spend.
          - Otherwise compiles the circuit via `compile()` or `compile_with_verification()`.
        """
        ps_res = self.presolve(
            target=target,
            observables=observables,
            target_hardware=target_hardware,
            policy=policy,
            output_full_solution=output_full_solution,
            include_marginals=include_marginals,
            marginal_qubits=marginal_qubits,
            job_id=job_id,
            estimated_shots=estimated_shots,
            max_total_seconds=max_total_seconds,
            presolve_kwargs=presolve_kwargs,
            stream=stream,
        )
        if ps_res.get("solved_classically") and not ps_res.get("should_route_to_qpu"):
            return {
                "source": "rosetta_classical_presolver",
                "presolve_result": ps_res,
                "compile_result": None,
            }

        if use_verification:
            comp_res = self.compile_with_verification(
                target=target,
                target_hardware=target_hardware,
                stream=stream,
                **compile_kwargs,
            )
        else:
            comp_res = self.compile(
                target=target,
                target_hardware=target_hardware,
                stream=stream,
                **compile_kwargs,
            )

        return {
            "source": (
                "rosetta_precompiler_shadow_audit"
                if ps_res.get("solved_classically")
                else "rosetta_precompiler"
            ),
            "presolve_result": ps_res,
            "compile_result": comp_res,
        }

    # =========================================================================
    # SERVER-BACKED VERIFICATION, QED & DISTANCE-3 STEANE WORKFLOWS
    # =========================================================================

    def compile_with_verification(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        target_hardware: str = "ibm_nighthawk_r2",
        enable_clifford_doping: bool = False,
        enable_spacetime: bool = True,
        enable_quantinuum_qec: Optional[bool] = None,
        enable_quantinuum_steane: bool = False,
        doping_kwargs: Optional[Dict[str, Any]] = None,
        spacetime_kwargs: Optional[Dict[str, Any]] = None,
        quantinuum_qec_kwargs: Optional[Dict[str, Any]] = None,
        quantinuum_steane_kwargs: Optional[Dict[str, Any]] = None,
        backend: Optional[Any] = None,
        calibration: Optional[Dict[str, Any]] = None,
        stream: bool = False,
        verify_digest: bool = False,
        allow_experimental_mitigation: bool = False,
        **compile_kwargs: Any,
    ) -> Dict[str, Any]:
        """
        One-call server-side precompilation plus verification/mitigation/QEC
        inside the private Amazon SageMaker AI container (Annual / Enterprise).
        """
        is_quantinuum = self._is_quantinuum_target(target_hardware)
        if is_quantinuum and enable_clifford_doping and not enable_quantinuum_steane:
            raise ValueError(
                "On Quantinuum targets, combine enable_clifford_doping=True with "
                "enable_quantinuum_steane=True for logical Clifford Doping on "
                "[[7, 1, 3]] Steane, or use enable_quantinuum_qec=True for QED/Iceberg."
            )
        if not is_quantinuum and enable_quantinuum_steane:
            raise ValueError(
                "enable_quantinuum_steane=True targets Quantinuum circuits "
                "(quantinuum_h1, quantinuum_h2, quantinuum_helios)."
            )
        if enable_quantinuum_steane and enable_quantinuum_qec:
            raise ValueError(
                "enable_quantinuum_steane=True and enable_quantinuum_qec=True are "
                "mutually exclusive; select either Steane [[7, 1, 3]] QEC or QED/Iceberg."
            )

        effective_compile_kwargs = dict(compile_kwargs)
        routing_pass = effective_compile_kwargs.get("routing_pass", "double")
        hw_lower = (target_hardware or "").strip().lower()
        if (
            not is_quantinuum
            and enable_clifford_doping
            and hw_lower.startswith("ibm_nighthawk")
            and "routing_pass" not in effective_compile_kwargs
        ):
            routing_pass = "single"
            effective_compile_kwargs["routing_pass"] = routing_pass

        self._validate_routing_pass(
            routing_pass=routing_pass,
            allow_experimental_mitigation=allow_experimental_mitigation,
        )

        run_q_qec = False
        if is_quantinuum and not enable_quantinuum_steane:
            run_q_qec = (
                bool(enable_quantinuum_qec)
                if enable_quantinuum_qec is not None
                else bool(enable_spacetime or quantinuum_qec_kwargs is not None)
            )

        payload, virtual_mapping, processed_target = self._build_payload(
            target=target,
            target_hardware=target_hardware,
            backend=backend,
            calibration=calibration,
            enable_spacetime=(False if is_quantinuum else bool(enable_spacetime)),
            spacetime_kwargs=spacetime_kwargs,
            enable_clifford_doping=bool(enable_clifford_doping),
            doping_kwargs=doping_kwargs,
            enable_quantinuum_qec=run_q_qec,
            quantinuum_qec_kwargs=quantinuum_qec_kwargs,
            enable_quantinuum_steane=bool(enable_quantinuum_steane),
            quantinuum_steane_kwargs=quantinuum_steane_kwargs,
            **effective_compile_kwargs,
        )

        result = self._invoke(payload, stream=stream)

        if verify_digest and not self.verify_output_digest(result):
            raise RuntimeError(
                "Output SHA-256 verification failed on compiled circuit payload."
            )

        if (
            virtual_mapping
            and hasattr(processed_target, "num_qubits")
            and virtual_mapping != list(range(processed_target.num_qubits))
        ):
            result["virtual_mapping"] = virtual_mapping
        return result

    @staticmethod
    def post_select_spacetime_counts(
        counts: Dict[str, int],
        compile_result: Dict[str, Any],
        kernel_index: Optional[int] = None,
        circuit: Optional[QuantumCircuit] = None,
        data_measured_last: bool = True,
    ) -> Tuple[Dict[str, int], float]:
        """
        Filters Aer/hardware count strings keeping only shots where every
        verified parity check matched its expected eigenvalue bit and every
        spectator probe measured '0'.
        """
        diag = compile_result.get("diagnostics") or {}
        st_info = diag.get("spacetime_verifier") or {}
        if kernel_index is not None:
            per_kernel = (
                st_info.get("per_kernel_reports")
                or diag.get("kernel_spacetime_verifiers")
            )
            if isinstance(per_kernel, list):
                st_info = per_kernel[int(kernel_index)]

        exp_sym = st_info.get("expected_symmetry_bits") or []
        n_spec_rounds = int(st_info.get("spectator_rounds", 0))
        expected_sym_str = (
            "".join(str(b) for b in reversed(exp_sym)) if exp_sym else None
        )
        sym_reg_name = st_info.get("symmetry_register_name") or (
            "symmetry_syndrome" if expected_sym_str is not None else None
        )
        spec_reg_names = set(
            st_info.get("spectator_register_names")
            or [
                "spectator_traces" if r == 0 else f"spectator_traces_{r}"
                for r in range(n_spec_rounds)
            ]
        )

        total_shots = sum(counts.values())
        if total_shots == 0:
            return {}, 0.0

        kept: Dict[str, int] = {}
        kept_shots = 0

        if circuit is not None:
            reg_order = [r.name for r in reversed(circuit.cregs)]
            for bitstr, freq in counts.items():
                parts = bitstr.split(" ")
                reg_map = dict(zip(reg_order, parts))
                ok = True
                for s_name in spec_reg_names:
                    if s_name in reg_map and "1" in reg_map[s_name]:
                        ok = False
                        break
                if ok and sym_reg_name and expected_sym_str is not None:
                    if reg_map.get(sym_reg_name) != expected_sym_str:
                        ok = False
                if ok:
                    data_parts = [
                        reg_map[name]
                        for name in reg_order
                        if name not in spec_reg_names and name != sym_reg_name
                    ]
                    data_key = " ".join(data_parts) if data_parts else bitstr
                    kept[data_key] = kept.get(data_key, 0) + freq
                    kept_shots += freq
        else:
            n_aux = n_spec_rounds + (1 if expected_sym_str is not None else 0)
            for bitstr, freq in counts.items():
                parts = bitstr.split(" ")
                if len(parts) > n_aux and data_measured_last:
                    n_data = len(parts) - n_aux
                    data_parts = parts[:n_data]
                    aux_parts = parts[n_data:]
                else:
                    aux_parts = parts[:n_aux]
                    data_parts = parts[n_aux:]

                idx = 0
                ok = True
                for _ in range(n_spec_rounds):
                    if idx < len(aux_parts) and "1" in aux_parts[idx]:
                        ok = False
                        break
                    idx += 1
                if ok and expected_sym_str is not None:
                    if idx < len(aux_parts) and aux_parts[idx] != expected_sym_str:
                        ok = False
                    idx += 1
                if ok:
                    data_key = " ".join(data_parts) if data_parts else bitstr
                    kept[data_key] = kept.get(data_key, 0) + freq
                    kept_shots += freq

        return kept, round(kept_shots / total_shots, 4)

    @staticmethod
    def post_select_quantinuum_counts(
        counts: Dict[Union[str, Tuple[int, ...]], int],
        compile_result: Dict[str, Any],
        circuit: Optional[Circuit] = None,
        bit_order: Optional[Sequence[Any]] = None,
    ) -> Tuple[Dict[str, int], float]:
        """
        Post-selects Quantinuum shot counts from PyTKET tuple keys or Qiskit/Aer
        space-separated bitstrings across hybrid/symmetry/leakage and Iceberg QED modes.
        """
        diag = compile_result.get("diagnostics") or compile_result
        qec_info = diag.get("quantinuum_qec") or {}
        iceberg = qec_info.get("iceberg") or {}

        total_shots = sum(counts.values())
        if total_shots == 0:
            return {}, 0.0

        resolved_circ = circuit
        if resolved_circ is None and "optimized_circuit_dict" in compile_result:
            Circuit, _ = _require_pytket()
            resolved_circ = Circuit.from_dict(compile_result["optimized_circuit_dict"])

        sample_key = next(iter(counts.keys()))
        is_tuple_counts = isinstance(sample_key, tuple)

        reg_names_order: List[str] = []
        reg_slices: Dict[str, List[int]] = {}
        if is_tuple_counts:
            bits_seq = (
                list(bit_order)
                if bit_order is not None
                else (list(resolved_circ.bits) if resolved_circ is not None else [])
            )
            if not bits_seq:
                raise ValueError(
                    "Pass `circuit` or `bit_order` when post-selecting PyTKET tuple counts."
                )
            for idx, b in enumerate(bits_seq):
                if b.reg_name not in reg_slices:
                    reg_names_order.append(b.reg_name)
                    reg_slices[b.reg_name] = []
                reg_slices[b.reg_name].append(idx)
        elif resolved_circ is not None:
            seen: List[str] = []
            for b in resolved_circ.bits:
                if b.reg_name not in seen:
                    seen.append(b.reg_name)
            reg_names_order = list(reversed(seen))

        def _extract_reg_bits(key: Union[str, Tuple[int, ...]]) -> Dict[str, List[int]]:
            if is_tuple_counts:
                tup = key  # type: ignore[assignment]
                return {
                    rname: [int(tup[i]) for i in idxs]
                    for rname, idxs in reg_slices.items()
                }
            parts = str(key).split(" ")
            if reg_names_order and len(parts) == len(reg_names_order):
                return {
                    rname: [int(ch) for ch in reversed(part)]
                    for rname, part in zip(reg_names_order, parts)
                }
            return {"_raw": [int(ch) for ch in reversed(parts[0])]}

        kept: Dict[str, int] = {}
        kept_shots = 0

        # Path 1: Iceberg QED logical decoding
        if iceberg.get("encoded"):
            data_reg = iceberg.get("data_register_name", "iceberg_data")
            syn_regs = list(iceberg.get("syndrome_register_names") or [])
            k_logical = int(iceberg["logical_qubits"])
            k_eff = int(iceberg["effective_logical_qubits"])
            b_idx = int(iceberg["bottom_qubit_index"])

            for key, freq in counts.items():
                rmap = _extract_reg_bits(key)
                if any(
                    any(bit != 0 for bit in rmap.get(sreg, []))
                    for sreg in syn_regs
                ):
                    continue

                code_bits = rmap.get(data_reg)
                if not code_bits or len(code_bits) <= b_idx:
                    continue
                if (sum(code_bits) % 2) != 0:
                    continue

                mb = code_bits[b_idx]
                if k_eff > k_logical and (code_bits[k_logical] ^ mb) != 0:
                    continue

                logical_bits = [code_bits[i] ^ mb for i in range(k_logical)]
                bitstr = "".join(str(b) for b in reversed(logical_bits))
                kept[bitstr] = kept.get(bitstr, 0) + freq
                kept_shots += freq

            return kept, round(kept_shots / total_shots, 4)

        # Path 2: Symmetry + leakage post-selection
        sym_reg = qec_info.get("symmetry_register_name")
        exp_sym = list(qec_info.get("expected_symmetry_bits") or [])
        leak_reg = qec_info.get("leakage_register_name")
        aux_regs = {r for r in (sym_reg, leak_reg) if r}

        for key, freq in counts.items():
            rmap = _extract_reg_bits(key)
            ok = True

            if leak_reg and leak_reg in rmap:
                if any(b != 0 for b in rmap[leak_reg]):
                    ok = False

            if ok and sym_reg and sym_reg in rmap and exp_sym:
                if rmap[sym_reg] != exp_sym:
                    ok = False

            if ok:
                data_keys = [
                    r
                    for r in (reg_names_order or list(rmap.keys()))
                    if r not in aux_regs and r in rmap
                ]
                if data_keys:
                    data_str = " ".join(
                        "".join(str(b) for b in reversed(rmap[r])) for r in data_keys
                    )
                else:
                    data_str = str(key)
                kept[data_str] = kept.get(data_str, 0) + freq
                kept_shots += freq

        return kept, round(kept_shots / total_shots, 4)

    def decode_steane_counts(
        self,
        counts: Union[Dict[Union[str, Tuple[int, ...]], int], np.ndarray],
        compile_result: Dict[str, Any],
        circuit: Optional[Any] = None,
        post_select_prep_flags: bool = True,
        kernel_index: Optional[int] = None,
    ) -> Tuple[Any, Dict[str, Any]]:
        """
        Proxies offline distance-3 [[7, 1, 3]] Steane decoding to the private
        Enterprise Amazon SageMaker AI container (`action='decode_steane'`).
        Supports PyTKET tuple counts, Qiskit/Aer bitstring counts, or 2D Stim
        measurement sample arrays.
        """
        metadata = compile_result.get("metadata") or {}
        kernel_metas = metadata.get("kernel_steane_metas")
        meta_view = (
            kernel_metas[int(kernel_index)]
            if (kernel_index is not None and isinstance(kernel_metas, list))
            else compile_result
        )

        if isinstance(counts, np.ndarray):
            resp = self._invoke(
                {
                    "action": "decode_steane",
                    "stim_samples": np.asarray(counts, dtype=np.uint8).tolist(),
                    "steane_meta": meta_view,
                    "post_select_prep_flags": bool(post_select_prep_flags),
                }
            )
            return np.asarray(resp["logical_bits"], dtype=np.uint8), resp["report"]

        if circuit is not None and hasattr(circuit, "to_dict"):
            circ_dict = circuit.to_dict()
        elif kernel_index is not None and "optimized_circuit_dicts" in compile_result:
            circ_dict = compile_result["optimized_circuit_dicts"][int(kernel_index)]
        elif "optimized_circuit_dict" in compile_result:
            circ_dict = compile_result["optimized_circuit_dict"]
        elif "optimized_circuit_dicts" in compile_result:
            circ_dict = compile_result["optimized_circuit_dicts"][0]
        else:
            raise ValueError(
                "Unable to resolve compiled Steane circuit_dict for decoding."
            )

        serialized_counts: Dict[str, int] = {}
        is_tuple_keys = bool(counts) and isinstance(next(iter(counts.keys())), tuple)
        for k, v in counts.items():
            key_str = (
                ",".join(str(int(b)) for b in k)
                if isinstance(k, tuple)
                else str(k)
            )
            serialized_counts[key_str] = int(v)

        resp = self._invoke(
            {
                "action": "decode_steane",
                "raw_counts": serialized_counts,
                "tuple_keys": is_tuple_keys,
                "steane_meta": meta_view,
                "circuit_dict": circ_dict,
                "post_select_prep_flags": bool(post_select_prep_flags),
            }
        )
        return resp["logical_counts"], resp["report"]

    @staticmethod
    def allocate_steane_shots(
        total_shots: int,
        compile_result: Dict[str, Any],
        min_shots_per_kernel: int = 1,
    ) -> List[int]:
        """
        Importance-weighted shot allocation across a Steane logical Clifford-doped
        ensemble proportional to |w_r| / sum_j |w_j|.
        """
        meta = compile_result.get("metadata", compile_result)
        weights = np.asarray(meta["kernel_weights"], dtype=float)
        n_k = len(weights)
        total = max(n_k * int(min_shots_per_kernel), int(total_shots))
        abs_w = np.abs(weights)
        probs = abs_w / np.sum(abs_w)

        raw = np.maximum(int(min_shots_per_kernel), np.rint(probs * total).astype(int))
        diff = int(total - int(np.sum(raw)))
        if diff != 0:
            order = np.argsort(-abs_w)
            idx = 0
            while diff != 0:
                target = int(order[idx % n_k])
                if diff > 0:
                    raw[target] += 1
                    diff -= 1
                elif raw[target] > int(min_shots_per_kernel):
                    raw[target] -= 1
                    diff += 1
                idx += 1
        return [int(x) for x in raw]

    @staticmethod
    def expectation_from_steane_decoded(
        decoded: Union[np.ndarray, Dict[str, int]],
        support_qubits: Sequence[int],
    ) -> float:
        """
        Computes <Z_{support}> in [-1, 1] from decoded Steane logical bits
        (either a 2D array or a logical count dict).
        """
        supp = [int(q) for q in support_qubits]
        if isinstance(decoded, np.ndarray):
            if decoded.shape[0] == 0:
                return 0.0
            parities = np.sum(decoded[:, supp], axis=1) % 2
            return float(np.mean(1.0 - 2.0 * parities))

        total = sum(decoded.values())
        if total == 0:
            return 0.0
        acc = 0.0
        for bitstr, freq in decoded.items():
            n = len(bitstr)
            par = sum(int(bitstr[n - 1 - q]) for q in supp) % 2
            acc += freq * (1.0 if par == 0 else -1.0)
        return float(acc / total)

    # =========================================================================
    # QASM EXPORT & Q-CTRL FIRE OPAL INTEROPERABILITY
    # =========================================================================

    @staticmethod
    def _resolve_logical_layout(
        final_layout: Optional[Dict[Any, Any]] = None,
        virtual_mapping: Optional[List[int]] = None,
    ) -> Optional[Dict[int, int]]:
        if not final_layout:
            return None
        sent_layout = {int(k): int(v) for k, v in final_layout.items()}
        if virtual_mapping and len(virtual_mapping) == len(sent_layout):
            remapped = {
                int(virtual_mapping[sent_l]): sent_layout[sent_l]
                for sent_l in range(len(sent_layout))
                if sent_l in sent_layout
            }
            if len(remapped) == len(sent_layout):
                return remapped
        return sent_layout

    @classmethod
    def _compact_to_active_qubits(
        cls,
        circuit: QuantumCircuit,
        final_layout: Optional[Dict[Any, Any]] = None,
        virtual_mapping: Optional[List[int]] = None,
    ) -> QuantumCircuit:
        QuantumCircuitCls, _, _ = _require_qiskit()

        resolved_layout = cls._resolve_logical_layout(
            final_layout=final_layout,
            virtual_mapping=virtual_mapping,
        )
        ordered_phys: List[int] = []
        seen: set = set()

        if resolved_layout:
            for log_idx in sorted(resolved_layout.keys()):
                p = int(resolved_layout[log_idx])
                if 0 <= p < circuit.num_qubits and p not in seen:
                    ordered_phys.append(p)
                    seen.add(p)

        for inst in circuit.data:
            if inst.operation.name not in ("barrier", "delay", "id"):
                for q in inst.qubits:
                    p = circuit.find_bit(q).index
                    if p not in seen:
                        ordered_phys.append(p)
                        seen.add(p)

        if not ordered_phys:
            return circuit.copy()

        if ordered_phys == list(range(circuit.num_qubits)):
            return circuit.copy()

        phys_to_new = {p: i for i, p in enumerate(ordered_phys)}
        compact = QuantumCircuitCls(len(ordered_phys), circuit.num_clbits)
        compact.name = circuit.name
        for inst in circuit.data:
            if inst.operation.name in ("barrier", "delay"):
                continue
            q_idxs = [circuit.find_bit(q).index for q in inst.qubits]
            if not all(q in phys_to_new for q in q_idxs):
                continue
            mq = [compact.qubits[phys_to_new[q]] for q in q_idxs]
            mc = [compact.clbits[circuit.find_bit(c).index] for c in inst.clbits]
            compact.append(inst.operation, mq, mc)
        return compact

    @staticmethod
    def _has_logical_measurements(circuit: QuantumCircuit) -> bool:
        return any(
            inst.operation.name == "measure"
            and not (
                inst.clbits
                and any(
                    reg.name.startswith(_ANCILLARY_CREG_PREFIXES)
                    for reg, _ in circuit.find_bit(inst.clbits[0]).registers
                )
            )
            for inst in circuit.data
        )

    @classmethod
    def to_qasm2(
        cls,
        compile_result: Dict[str, Any],
        compact_active_qubits: bool = True,
        append_measurements: bool = True,
        hydrate_ensemble: bool = True,
    ) -> Union[str, List[str]]:
        qasm2 = _require_qiskit_qasm2()

        compiled_obj = cls.deserialize_result(
            compile_result, hydrate_ensemble=hydrate_ensemble
        )
        diagnostics = compile_result.get("diagnostics") or {}
        final_layout = diagnostics.get("final_layout")
        virtual_mapping = compile_result.get("virtual_mapping")

        if _is_pytket_circuit(compiled_obj):
            _, tk_to_qiskit = _require_pytket_qiskit()
            tk_copy = compiled_obj.copy()
            tk_copy.replace_implicit_wire_swaps()
            circuits = [tk_to_qiskit(tk_copy)]
            was_list = False
        elif isinstance(compiled_obj, list):
            circuits = []
            tk_to_qiskit_fn = None
            for item in compiled_obj:
                if _is_pytket_circuit(item):
                    if tk_to_qiskit_fn is None:
                        _, tk_to_qiskit_fn = _require_pytket_qiskit()
                    tk_copy = item.copy()
                    tk_copy.replace_implicit_wire_swaps()
                    circuits.append(tk_to_qiskit_fn(tk_copy))
                else:
                    circuits.append(item)
            was_list = True
        else:
            circuits = [compiled_obj]
            was_list = False

        qasm_strings: List[str] = []
        for circ in circuits:
            qc = (
                cls._compact_to_active_qubits(
                    circ,
                    final_layout=final_layout,
                    virtual_mapping=virtual_mapping,
                )
                if compact_active_qubits
                else circ.copy()
            )
            if append_measurements and not cls._has_logical_measurements(qc):
                qc.measure_all()
            qasm_strings.append(qasm2.dumps(qc))

        return qasm_strings if was_list else qasm_strings[0]

    @classmethod
    def estimate_fire_opal_function_size(
        cls,
        circuits: List[QuantumCircuit],
        routing_depth_factor: float = 1.5,
    ) -> str:
        max_active = 0
        max_d2q = 0
        scale = max(1.0, float(routing_depth_factor))
        for qc in circuits:
            active_qs = {
                qc.find_bit(q).index
                for inst in qc.data
                if inst.operation.name not in ("barrier", "delay", "id")
                for q in inst.qubits
            }
            max_active = max(max_active, len(active_qs) or qc.num_qubits)
            max_d2q = max(max_d2q, cls._two_qubit_depth(qc))

        est_routed_d2q = int(np.ceil(max_d2q * scale))
        if max_active > 100 or est_routed_d2q > 100:
            return "L"
        if max_active > 40 or est_routed_d2q > 40:
            return "M"
        return "S"

    def submit_to_fire_opal(
        self,
        compile_result: Dict[str, Any],
        mode: str = "qiskit_function",
        backend_name: Optional[str] = None,
        shots: int = 2048,
        primitive: str = "sampler",
        observables: Optional[Any] = None,
        instance: Optional[str] = None,
        function_size: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        perf_mgmt_function: Optional[Any] = None,
        credentials: Optional[Any] = None,
        validate_circuits: bool = True,
        compact_active_qubits: bool = True,
        append_measurements: bool = True,
        routing_depth_factor: float = 1.5,
        allow_experimental_mitigation: bool = False,
    ) -> Dict[str, Any]:
        diagnostics = compile_result.get("diagnostics") or {}
        metadata = compile_result.get("metadata") or {}
        mitigation_level = int(metadata.get("mitigation_level", 1))
        has_verification = bool(
            diagnostics.get("spacetime_verifier")
            or diagnostics.get("clifford_doping")
            or diagnostics.get("quantinuum_qec")
            or diagnostics.get("quantinuum_steane")
        )
        if (
            mitigation_level in (2, 3, 4) or has_verification
        ) and not allow_experimental_mitigation:
            raise ValueError(
                "compile_result contains verification or QEC passes, which are "
                "incompatible with Q-CTRL Fire Opal runtime suppression. "
                "Recompile with routing_pass='single' or use "
                "client.compile_and_run(..., fire_opal_mode=...)."
            )

        compiled_obj = self.deserialize_result(compile_result, hydrate_ensemble=True)
        final_layout = diagnostics.get("final_layout")
        virtual_mapping = compile_result.get("virtual_mapping")

        if _is_pytket_circuit(compiled_obj):
            _, tk_to_qiskit = _require_pytket_qiskit()
            tk_copy = compiled_obj.copy()
            tk_copy.replace_implicit_wire_swaps()
            raw_circuits = [tk_to_qiskit(tk_copy)]
        elif isinstance(compiled_obj, list):
            raw_circuits = []
            tk_to_qiskit_fn = None
            for item in compiled_obj:
                if _is_pytket_circuit(item):
                    if tk_to_qiskit_fn is None:
                        _, tk_to_qiskit_fn = _require_pytket_qiskit()
                    tk_copy = item.copy()
                    tk_copy.replace_implicit_wire_swaps()
                    raw_circuits.append(tk_to_qiskit_fn(tk_copy))
                else:
                    raw_circuits.append(item)
        else:
            raw_circuits = [compiled_obj]

        prepared_circuits: List[QuantumCircuit] = []
        for circ in raw_circuits:
            qc = (
                self._compact_to_active_qubits(
                    circ,
                    final_layout=final_layout,
                    virtual_mapping=virtual_mapping,
                )
                if compact_active_qubits
                else circ.copy()
            )
            if (
                primitive.lower() == "sampler"
                and append_measurements
                and not self._has_logical_measurements(qc)
            ):
                qc.measure_all()
            prepared_circuits.append(qc)

        if mode == "qiskit_function":
            if backend_name is None:
                raise ValueError(
                    "backend_name (e.g., 'ibm_phoenix', 'ibm_miami', 'ibm_fez') "
                    "is required for Q-CTRL Performance Management."
                )

            perf_mgmt = perf_mgmt_function
            if perf_mgmt is None:
                try:
                    from qiskit_ibm_catalog import QiskitFunctionsCatalog
                except ImportError as exc:
                    raise ImportError(
                        "Install qiskit-ibm-catalog to use Q-CTRL Performance Management: "
                        "pip install qiskit-ibm-catalog"
                    ) from exc
                catalog = QiskitFunctionsCatalog()
                perf_mgmt = catalog.load("q-ctrl/performance-management")

            prim = primitive.lower().strip()
            if prim == "estimator":
                if observables is None:
                    raise ValueError(
                        "observables must be provided when primitive='estimator'."
                    )
                if isinstance(observables, list) and len(observables) == len(prepared_circuits):
                    pubs = [(qc, obs) for qc, obs in zip(prepared_circuits, observables)]
                else:
                    pubs = [(qc, observables) for qc in prepared_circuits]
            elif prim == "sampler":
                pubs = [(qc,) for qc in prepared_circuits]
            else:
                raise ValueError("primitive must be 'sampler' or 'estimator'.")

            resolved_size = function_size or self.estimate_fire_opal_function_size(
                prepared_circuits,
                routing_depth_factor=routing_depth_factor,
            )
            run_options = dict(options or {})
            if prim == "sampler" and "default_shots" not in run_options:
                run_options["default_shots"] = int(shots)

            run_kwargs: Dict[str, Any] = {
                "primitive": prim,
                "pubs": pubs,
                "backend_name": backend_name,
                "function_size": resolved_size,
                "options": run_options,
            }
            if instance is not None:
                run_kwargs["instance"] = instance

            job = perf_mgmt.run(**run_kwargs)
            return {
                "provider": "qctrl_fire_opal_qiskit_function",
                "primitive": prim,
                "backend_name": backend_name,
                "function_size": resolved_size,
                "job": job,
                "circuits": prepared_circuits,
                "circuit_signs": metadata.get("circuit_signs", [1]),
                "kernel_weights": metadata.get("kernel_weights"),
                "gamma": metadata.get("gamma", 1.0),
            }

        if mode == "fireopal_sdk":
            if credentials is None or backend_name is None:
                raise ValueError(
                    "Both credentials (from fireopal.credentials.make_credentials_for_*) "
                    "and backend_name are required for mode='fireopal_sdk'."
                )
            try:
                import fireopal as fo
            except ImportError as exc:
                raise ImportError(
                    "Install fire-opal to use standalone Fire Opal submission: "
                    "pip install fire-opal"
                ) from exc

            qasm2 = _require_qiskit_qasm2()

            qasm_list = [qasm2.dumps(qc) for qc in prepared_circuits]
            validation_result = None
            if validate_circuits:
                validation_result = fo.validate(
                    circuits=qasm_list,
                    credentials=credentials,
                    backend_name=backend_name,
                )
                if validation_result.get("results"):
                    raise ValueError(
                        f"Fire Opal circuit validation reported issues: {validation_result}"
                    )

            job = fo.execute(
                circuits=qasm_list,
                shot_count=int(shots),
                credentials=credentials,
                backend_name=backend_name,
            )
            return {
                "provider": "qctrl_fire_opal_sdk",
                "backend_name": backend_name,
                "job": job,
                "validation": validation_result,
                "qasm_circuits": qasm_list,
                "circuit_signs": metadata.get("circuit_signs", [1]),
                "kernel_weights": metadata.get("kernel_weights"),
                "gamma": metadata.get("gamma", 1.0),
            }

        raise ValueError(
            f"Unsupported Fire Opal mode '{mode}'. Use 'qiskit_function' or 'fireopal_sdk'."
        )

    @staticmethod
    def recombine_qpd_expectation(
        kernel_expvals: Sequence[float], compile_result: Dict[str, Any]
    ) -> float:
        """
        Computes the unbiased Clifford-doped quasi-probability expectation estimate:
          - Weighted / exact-enumeration ensembles: E[O] = sum_i(kernel_weights[i] * expval_i)
          - Legacy uniform-sample ensembles: E[O] = gamma * mean_i(sign_i * expval_i).
        """
        metadata = compile_result.get("metadata") or compile_result
        weights = metadata.get("kernel_weights")
        if weights is None:
            weights = (metadata.get("qpd_patch_manifest") or {}).get("kernel_weights")

        if weights is not None:
            if len(kernel_expvals) != len(weights):
                raise ValueError(
                    f"Expected {len(weights)} kernel expectation values, received {len(kernel_expvals)}."
                )
            return float(
                np.dot(
                    np.asarray(weights, dtype=float),
                    np.asarray(kernel_expvals, dtype=float),
                )
            )

        signs = metadata.get("circuit_signs") or [1] * len(kernel_expvals)
        gamma = float(metadata.get("gamma", 1.0))
        if len(kernel_expvals) != len(signs):
            raise ValueError(
                f"Expected {len(signs)} kernel expectation values, received {len(kernel_expvals)}."
            )
        weighted = [float(s) * float(v) for s, v in zip(signs, kernel_expvals)]
        return float(gamma * np.mean(weighted)) if weighted else 0.0

    @classmethod
    def verify_output_digest(cls, compile_result: Dict[str, Any]) -> bool:
        expected = (compile_result.get("diagnostics") or {}).get("output_sha256")
        if not expected:
            return False
        actual = cls._compute_output_sha256(compile_result)
        return actual == expected

    @staticmethod
    def _count_two_qubit_gates(circuit: QuantumCircuit) -> int:
        count = 0
        for inst in circuit.data:
            name = inst.operation.name
            if name in ("barrier", "measure", "delay", "reset"):
                continue
            if len(inst.qubits) == 2:
                count += 3 if name == "swap" else 1
        return count

    @staticmethod
    def _two_qubit_depth(circuit: QuantumCircuit) -> int:
        return int(
            circuit.depth(
                filter_function=lambda inst: len(inst.qubits) == 2
                and inst.operation.name not in ("barrier", "measure", "delay", "reset")
            )
        )

    @staticmethod
    def _compute_pytket_statevector_fidelity(
        target_tk: Circuit,
        compiled_tk: Circuit,
        max_sim_qubits: int = 12,
    ) -> Union[float, str]:
        """
        Computes exact pure-state fidelity natively in PyTKET without requiring
        Qiskit or pytket-qiskit.
        """
        CircuitCls, OpType = _require_pytket()
        noop_op = getattr(OpType, "noop", None)

        if (
            target_tk.n_qubits == 0
            or target_tk.n_qubits != compiled_tk.n_qubits
            or target_tk.n_qubits > max_sim_qubits
        ):
            return "N/A"

        def _strip_terminal_meas(circ: Circuit) -> Optional[Circuit]:
            c_copy = circ.copy()
            c_copy.replace_implicit_wire_swaps()
            clean = CircuitCls()
            for q in c_copy.qubits:
                clean.add_qubit(q)
            measured = set()
            for cmd in c_copy.get_commands():
                op_t = cmd.op.type
                if op_t in (OpType.Conditional, OpType.Reset):
                    return None
                if op_t == OpType.Measure:
                    for q in cmd.qubits:
                        measured.add(q)
                    continue
                if op_t == OpType.Barrier or (noop_op is not None and op_t == noop_op):
                    continue
                if any(q in measured for q in cmd.qubits):
                    return None
                clean.add_gate(cmd.op, list(cmd.qubits))
            return clean

        try:
            c_target = _strip_terminal_meas(target_tk)
            c_comp = _strip_terminal_meas(compiled_tk)
            if c_target is None or c_comp is None:
                return "N/A"
            sv_target = c_target.get_statevector()
            sv_comp = c_comp.get_statevector()
            return round(float(abs(np.vdot(sv_target, sv_comp)) ** 2), 4)
        except Exception:
            return "N/A"

    @staticmethod
    def _compute_layout_aware_fidelity(
        target_qc: QuantumCircuit,
        compiled_qc: QuantumCircuit,
        final_layout: Optional[Dict[Any, Any]] = None,
        virtual_mapping: Optional[List[int]] = None,
        max_sim_qubits: int = 12,
    ) -> Union[float, str]:
        n_log = target_qc.num_qubits
        if n_log == 0 or n_log > max_sim_qubits:
            return "N/A"
        try:
            QuantumCircuitCls, _, _ = _require_qiskit()
            from qiskit.quantum_info import (
                DensityMatrix,
                Statevector,
                partial_trace,
                state_fidelity,
            )

            c_target = target_qc.decompose().remove_final_measurements(inplace=False)
            c_clean = compiled_qc.remove_final_measurements(inplace=False)

            sent_layout = (
                {int(k): int(v) for k, v in final_layout.items()}
                if final_layout
                else {i: i for i in range(n_log)}
            )

            if virtual_mapping and len(virtual_mapping) == n_log:
                orig_layout = {
                    int(virtual_mapping[sent_l]): sent_layout[sent_l]
                    for sent_l in range(n_log)
                    if sent_l in sent_layout
                }
            else:
                orig_layout = sent_layout

            if len(orig_layout) != n_log:
                return "N/A"

            used_phys = set(orig_layout.values())
            for inst in c_clean.data:
                if inst.operation.name not in ("barrier", "measure", "id", "delay"):
                    for q in inst.qubits:
                        used_phys.add(c_clean.find_bit(q).index)

            used_phys = sorted(used_phys)
            if len(used_phys) > max_sim_qubits:
                return "N/A"

            old_to_compact = {old: idx for idx, old in enumerate(used_phys)}
            compact_qc = QuantumCircuitCls(len(used_phys))
            for inst in c_clean.data:
                if inst.operation.name in ("barrier", "measure", "delay"):
                    continue
                q_idxs = [c_clean.find_bit(q).index for q in inst.qubits]
                if all(q in old_to_compact for q in q_idxs):
                    compact_qc.append(
                        inst.operation,
                        [compact_qc.qubits[old_to_compact[q]] for q in q_idxs],
                    )

            remapped = {
                log_q: old_to_compact[phys_q] for log_q, phys_q in orig_layout.items()
            }
            sv_target = Statevector(c_target)
            sv_comp = Statevector(compact_qc)
            n_active = len(used_phys)

            if n_active == n_log:
                tensor = sv_comp.data.reshape([2] * n_active)
                axes = [n_active - 1 - remapped[n_log - 1 - a] for a in range(n_log)]
                sv_aligned = Statevector(np.transpose(tensor, axes).reshape(-1))
                return round(float(state_fidelity(sv_target, sv_aligned)), 4)
            else:
                active_data = set(remapped.values())
                trace_out = [q for q in range(n_active) if q not in active_data]
                kept = [q for q in range(n_active) if q not in trace_out]
                reduced_dm = partial_trace(sv_comp, trace_out)

                rho = reduced_dm.data.reshape([2] * (2 * n_log))
                ket_axes = [
                    n_log - 1 - kept.index(remapped[n_log - 1 - a])
                    for a in range(n_log)
                ]
                bra_axes = [n_log + ax for ax in ket_axes]
                rho_aligned = np.transpose(rho, ket_axes + bra_axes).reshape(
                    2**n_log, 2**n_log
                )
                return round(
                    float(state_fidelity(sv_target, DensityMatrix(rho_aligned))), 4
                )
        except Exception:
            return "N/A"

    # =========================================================================
    # PAYLOAD CONSTRUCTION & SAGEMAKER TRANSPORT
    # =========================================================================

    def _build_payload(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        target_hardware: str = "quantinuum_h1",
        k_cs: int = 15,
        epsilon: float = 0.01,
        base_pass: str = "double",
        routing_pass: str = "double",
        pec_samples: int = 100,
        max_operator_error: Optional[float] = None,
        max_gamma: Optional[float] = None,
        max_doped_gates: Optional[int] = None,
        compact_ensemble: bool = True,
        enforce_hw_angle_floor: bool = False,
        calibration: Optional[Dict[str, Any]] = None,
        backend: Optional[Any] = None,
        force_refresh_calibration: bool = False,
        enable_spacetime: bool = False,
        spacetime_kwargs: Optional[Dict[str, Any]] = None,
        enable_clifford_doping: bool = False,
        doping_kwargs: Optional[Dict[str, Any]] = None,
        enable_quantinuum_qec: bool = False,
        quantinuum_qec_kwargs: Optional[Dict[str, Any]] = None,
        enable_quantinuum_steane: bool = False,
        quantinuum_steane_kwargs: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Dict[str, Any], Optional[List[int]], Any]:
        payload: Dict[str, Any] = {
            "target_hardware": target_hardware,
            "k_cs": k_cs,
            "epsilon": epsilon,
            "base_pass": base_pass,
            "routing_pass": routing_pass,
            "enable_noise_mitigation": False,
            "pec_samples": pec_samples,
            "compact_ensemble": bool(compact_ensemble),
            "enforce_hw_angle_floor": bool(enforce_hw_angle_floor),
        }
        if max_operator_error is not None:
            payload["max_operator_error"] = float(max_operator_error)
        if max_gamma is not None:
            payload["max_gamma"] = float(max_gamma)
        if max_doped_gates is not None:
            payload["max_doped_gates"] = int(max_doped_gates)

        if enable_spacetime:
            payload["enable_spacetime"] = True
            if spacetime_kwargs:
                payload["spacetime_kwargs"] = dict(spacetime_kwargs)
        if enable_clifford_doping:
            payload["enable_clifford_doping"] = True
            if doping_kwargs:
                payload["doping_kwargs"] = dict(doping_kwargs)
        if enable_quantinuum_qec:
            payload["enable_quantinuum_qec"] = True
            if quantinuum_qec_kwargs:
                payload["quantinuum_qec_kwargs"] = dict(quantinuum_qec_kwargs)
        if enable_quantinuum_steane:
            payload["enable_quantinuum_steane"] = True
            if quantinuum_steane_kwargs:
                payload["quantinuum_steane_kwargs"] = dict(quantinuum_steane_kwargs)

        resolved_calibration = (
            calibration
            if calibration is not None
            else self.calibration_cache.get(
                target_hardware=target_hardware,
                backend=backend,
                force_refresh=force_refresh_calibration,
            )
        )
        is_quantinuum = self._is_quantinuum_target(target_hardware)

        if is_quantinuum and float(epsilon) <= 0.0 and calibration is None:
            resolved_calibration = dict(resolved_calibration or {})
            resolved_calibration["zzphase_fidelity"] = 1.0
            resolved_calibration.pop("two_qubit_error_rate", None)

        if resolved_calibration is not None:
            payload["calibration"] = resolved_calibration

        virtual_mapping: Optional[List[int]] = None
        processed_target = target

        if isinstance(target, dict):
            if "sparse_dict" in target:
                payload["sparse_state"] = target["sparse_dict"]
            else:
                payload["circuit_dict"] = target
        elif _is_qiskit_circuit(target):
            if is_quantinuum:
                qiskit_to_tk, _ = _require_pytket_qiskit()
                payload["circuit_dict"] = qiskit_to_tk(target).to_dict()
            else:
                if routing_pass == "single":
                    processed_target, virtual_mapping = (
                        VirtualSwapOptimizer.strip_terminal_swaps(target)
                    )
                payload["qiskit_qpy"] = self._serialize_qpy(processed_target)
        elif hasattr(target, "to_dict"):
            payload["circuit_dict"] = target.to_dict()
        else:
            raise ValueError(
                "Expected Qiskit QuantumCircuit, PyTKET Circuit, or dictionary."
            )

        return payload, virtual_mapping, processed_target

    @staticmethod
    def _consume_ndjson_line(line: str) -> Optional[Dict[str, Any]]:
        cleaned = line.strip()
        if not cleaned:
            return None
        msg = json.loads(cleaned)
        event = msg.get("event")
        if event == "result":
            return msg.get("payload")
        if event == "error":
            raise RuntimeError(
                f"SageMaker Streaming Compilation Error: {msg.get('payload')}"
            )
        return None

    def _invoke(
        self, payload: Dict[str, Any], stream: bool = False
    ) -> Dict[str, Any]:
        serialized_body = json.dumps(payload, cls=ComplexEncoder)

        if self.transport == "sagemaker":
            raw_bytes = serialized_body.encode("utf-8")
            use_gzip = len(raw_bytes) > SAGEMAKER_GZIP_THRESHOLD_BYTES
            body_bytes = gzip.compress(raw_bytes) if use_gzip else raw_bytes

            if len(body_bytes) > SAGEMAKER_REALTIME_SAFE_BYTES:
                size_mb = round(len(body_bytes) / (1024 * 1024), 2)
                raise ValueError(
                    f"Compressed payload ({size_mb} MB) exceeds Amazon SageMaker AI's "
                    "25 MB Real-Time endpoint limit. Payloads up to 100 MB require an "
                    "Annual / Enterprise AWS Marketplace license via client.compile_batch()."
                )

            attrs: List[str] = []
            if use_gzip:
                attrs.append("encoding=gzip")
            if stream:
                attrs.append("stream=true")

            invoke_kwargs: Dict[str, Any] = {
                "EndpointName": self.endpoint_name,
                "ContentType": "application/json",
                "Accept": "application/x-ndjson" if stream else "application/json",
                "Body": body_bytes,
            }
            if attrs:
                invoke_kwargs["CustomAttributes"] = ",".join(attrs)

            if stream:
                response = self._sm_runtime.invoke_endpoint_with_response_stream(
                    **invoke_kwargs
                )
                decoder = codecs.getincrementaldecoder("utf-8")()
                buf = ""
                final_result: Optional[Dict[str, Any]] = None

                for event in response["Body"]:
                    if "PayloadPart" in event:
                        buf += decoder.decode(event["PayloadPart"]["Bytes"])
                        while "\n" in buf:
                            line, buf = buf.split("\n", 1)
                            parsed = self._consume_ndjson_line(line)
                            if parsed is not None:
                                final_result = parsed
                    elif "ModelStreamError" in event:
                        raise RuntimeError(
                            f"SageMaker ModelStreamError: {event['ModelStreamError']}"
                        )
                    elif "InternalStreamFailure" in event:
                        raise RuntimeError(
                            f"SageMaker InternalStreamFailure: {event['InternalStreamFailure']}"
                        )

                buf += decoder.decode(b"", final=True)
                if buf.strip():
                    parsed = self._consume_ndjson_line(buf)
                    if parsed is not None:
                        final_result = parsed

                if final_result is None:
                    raise RuntimeError(
                        "SageMaker response stream ended without a compilation result."
                    )
                if isinstance(final_result, dict) and final_result.get("status") in (
                    "ERROR",
                    "COMPILER_FAULT",
                ):
                    raise RuntimeError(
                        f"SageMaker Streaming Compilation Error: {final_result}"
                    )
                return final_result

            response = self._sm_runtime.invoke_endpoint(**invoke_kwargs)
            raw = response["Body"].read().decode("utf-8")
            result = json.loads(raw)
            if isinstance(result, dict) and result.get("status") in (
                "ERROR",
                "COMPILER_FAULT",
            ):
                raise RuntimeError(f"SageMaker Compilation Error: {result}")
            return result

        if self.transport == "http":
            requests = _require_requests()
            req_headers = dict(self.headers)
            if stream:
                req_headers["Accept"] = "application/x-ndjson"
                with requests.post(
                    f"{self.base_url}/v1/precompile",
                    data=serialized_body,
                    headers=req_headers,
                    stream=True,
                    timeout=SAGEMAKER_STREAM_READ_TIMEOUT_S,
                ) as response:
                    if response.status_code != 200:
                        raise RuntimeError(
                            f"API Error {response.status_code}: {response.text}"
                        )
                    final_result = None
                    for line in response.iter_lines(decode_unicode=True):
                        if line:
                            parsed = self._consume_ndjson_line(line)
                            if parsed is not None:
                                final_result = parsed
                    if final_result is None:
                        raise RuntimeError(
                            "HTTP response stream ended without a compilation result."
                        )
                    return final_result

            response = requests.post(
                f"{self.base_url}/v1/precompile",
                data=serialized_body,
                headers=req_headers,
            )
            if response.status_code != 200:
                raise RuntimeError(f"API Error {response.status_code}: {response.text}")

            result = response.json()
            if result.get("task_id"):
                result = self._poll_result(result["task_id"])
            return result

        raise ValueError(
            "Client initialized without endpoint_name or base_url. "
            "Use compile_batch() (Annual / Enterprise license) or provide endpoint_name "
            "for Real-Time compile()."
        )

    def compile(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        target_hardware: str = "quantinuum_h1",
        k_cs: int = 15,
        epsilon: float = 0.01,
        base_pass: str = "double",
        routing_pass: str = "double",
        pec_samples: int = 100,
        max_operator_error: Optional[float] = None,
        max_gamma: Optional[float] = None,
        max_doped_gates: Optional[int] = None,
        compact_ensemble: bool = True,
        enforce_hw_angle_floor: bool = False,
        calibration: Optional[Dict[str, Any]] = None,
        backend: Optional[Any] = None,
        force_refresh_calibration: bool = False,
        verify_digest: bool = False,
        stream: bool = False,
        allow_experimental_mitigation: bool = False,
    ) -> Dict[str, Any]:
        self._validate_routing_pass(
            routing_pass=routing_pass,
            allow_experimental_mitigation=allow_experimental_mitigation,
        )

        if routing_pass == "double_statevector":
            if _is_qiskit_circuit(target):
                from qiskit.quantum_info import Statevector

                return self.encoder.auto_encode(
                    data=Statevector(target).data,
                    target_hardware=target_hardware,
                    k_cs=k_cs,
                    epsilon=epsilon,
                    base_pass=base_pass,
                    routing_pass="double",
                    pec_samples=pec_samples,
                    max_operator_error=max_operator_error,
                    max_gamma=max_gamma,
                    max_doped_gates=max_doped_gates,
                    compact_ensemble=compact_ensemble,
                    enforce_hw_angle_floor=enforce_hw_angle_floor,
                    calibration=calibration,
                    backend=backend,
                    force_refresh_calibration=force_refresh_calibration,
                    verify_digest=verify_digest,
                    stream=stream,
                    allow_experimental_mitigation=allow_experimental_mitigation,
                )
            raise ValueError("double_statevector requires a QuantumCircuit.")

        payload, virtual_mapping, processed_target = self._build_payload(
            target=target,
            target_hardware=target_hardware,
            k_cs=k_cs,
            epsilon=epsilon,
            base_pass=base_pass,
            routing_pass=routing_pass,
            pec_samples=pec_samples,
            max_operator_error=max_operator_error,
            max_gamma=max_gamma,
            max_doped_gates=max_doped_gates,
            compact_ensemble=compact_ensemble,
            enforce_hw_angle_floor=enforce_hw_angle_floor,
            calibration=calibration,
            backend=backend,
            force_refresh_calibration=force_refresh_calibration,
        )

        result = self._invoke(payload, stream=stream)

        if verify_digest and not self.verify_output_digest(result):
            raise RuntimeError(
                "Output SHA-256 verification failed on compiled circuit payload."
            )

        if (
            virtual_mapping
            and hasattr(processed_target, "num_qubits")
            and virtual_mapping != list(range(processed_target.num_qubits))
        ):
            result["virtual_mapping"] = virtual_mapping
        return result

    def compile_batch(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        model_name: str,
        s3_input_uri: str,
        s3_output_uri: str,
        target_hardware: str = "ibm_nighthawk_r3",
        instance_type: str = "ml.c5.2xlarge",
        compress_input: bool = True,
        poll_interval: int = 10,
        k_cs: int = 15,
        epsilon: float = 0.01,
        base_pass: str = "double",
        routing_pass: str = "single",
        pec_samples: int = 100,
        max_operator_error: Optional[float] = None,
        max_gamma: Optional[float] = None,
        max_doped_gates: Optional[int] = None,
        compact_ensemble: bool = True,
        enforce_hw_angle_floor: bool = False,
        calibration: Optional[Dict[str, Any]] = None,
        backend: Optional[Any] = None,
        force_refresh_calibration: bool = False,
        enable_spacetime: bool = False,
        spacetime_kwargs: Optional[Dict[str, Any]] = None,
        enable_clifford_doping: bool = False,
        doping_kwargs: Optional[Dict[str, Any]] = None,
        enable_quantinuum_qec: bool = False,
        quantinuum_qec_kwargs: Optional[Dict[str, Any]] = None,
        enable_quantinuum_steane: bool = False,
        quantinuum_steane_kwargs: Optional[Dict[str, Any]] = None,
        verify_digest: bool = False,
        allow_experimental_mitigation: bool = False,
    ) -> Dict[str, Any]:
        self._validate_routing_pass(
            routing_pass=routing_pass,
            allow_experimental_mitigation=allow_experimental_mitigation,
        )

        payload, virtual_mapping, processed_target = self._build_payload(
            target=target,
            target_hardware=target_hardware,
            k_cs=k_cs,
            epsilon=epsilon,
            base_pass=base_pass,
            routing_pass=routing_pass,
            pec_samples=pec_samples,
            max_operator_error=max_operator_error,
            max_gamma=max_gamma,
            max_doped_gates=max_doped_gates,
            compact_ensemble=compact_ensemble,
            enforce_hw_angle_floor=enforce_hw_angle_floor,
            calibration=calibration,
            backend=backend,
            force_refresh_calibration=force_refresh_calibration,
            enable_spacetime=enable_spacetime,
            spacetime_kwargs=spacetime_kwargs,
            enable_clifford_doping=enable_clifford_doping,
            doping_kwargs=doping_kwargs,
            enable_quantinuum_qec=enable_quantinuum_qec,
            quantinuum_qec_kwargs=quantinuum_qec_kwargs,
            enable_quantinuum_steane=enable_quantinuum_steane,
            quantinuum_steane_kwargs=quantinuum_steane_kwargs,
        )

        s3 = self._boto3_client("s3")
        sm = self._boto3_client("sagemaker")

        job_id = f"rosetta-batch-{int(time.time())}"
        in_parsed = urlparse(s3_input_uri)
        in_bucket = in_parsed.netloc
        in_path = in_parsed.path.lstrip("/")
        if not in_path or in_path.endswith("/"):
            in_key = f"{in_path}{job_id}.json"
        else:
            in_key = in_path
        effective_input_uri = f"s3://{in_bucket}/{in_key}"

        raw_bytes = json.dumps(payload, cls=ComplexEncoder).encode("utf-8")
        body_bytes = gzip.compress(raw_bytes) if compress_input else raw_bytes
        if len(body_bytes) > 100 * 1024 * 1024:
            raise ValueError(
                "Compressed input exceeds SageMaker Batch Transform's 100 MB per-record limit."
            )

        s3.put_object(
            Bucket=in_bucket,
            Key=in_key,
            Body=body_bytes,
            ContentType="application/json",
        )

        sm.create_transform_job(
            TransformJobName=job_id,
            ModelName=model_name,
            MaxPayloadInMB=100,
            BatchStrategy="SingleRecord",
            TransformInput={
                "DataSource": {
                    "S3DataSource": {
                        "S3DataType": "S3Prefix",
                        "S3Uri": effective_input_uri,
                    }
                },
                "ContentType": "application/json",
                "SplitType": "None",
            },
            TransformOutput={
                "S3OutputPath": s3_output_uri,
                "AssembleWith": "None",
            },
            TransformResources={
                "InstanceType": instance_type,
                "InstanceCount": 1,
            },
        )

        while True:
            desc = sm.describe_transform_job(TransformJobName=job_id)
            status = desc["TransformJobStatus"]
            if status == "Completed":
                break
            if status in ("Failed", "Stopped"):
                raise RuntimeError(
                    f"SageMaker Batch Transform failed ({status}): "
                    f"{desc.get('FailureReason')}"
                )
            time.sleep(poll_interval)

        out_parsed = urlparse(s3_output_uri)
        out_prefix = out_parsed.path.strip("/")
        out_filename = f"{Path(in_key).name}.out"
        out_key = f"{out_prefix}/{out_filename}" if out_prefix else out_filename

        obj = s3.get_object(Bucket=out_parsed.netloc, Key=out_key)
        result = json.loads(obj["Body"].read().decode("utf-8"))

        if isinstance(result, dict) and result.get("status") in (
            "ERROR",
            "COMPILER_FAULT",
        ):
            raise RuntimeError(f"SageMaker Batch Compilation Error: {result}")

        if verify_digest and not self.verify_output_digest(result):
            raise RuntimeError(
                "Output SHA-256 verification failed on Batch Transform output."
            )

        if (
            virtual_mapping
            and hasattr(processed_target, "num_qubits")
            and virtual_mapping != list(range(processed_target.num_qubits))
        ):
            result["virtual_mapping"] = virtual_mapping

        result["batch_transform_job_name"] = job_id
        return result

    # =========================================================================
    # DIRECT HARDWARE SUBMISSION & END-TO-END RUNNER
    # =========================================================================

    @staticmethod
    def _ensure_tket_data_measurements(tk_circ: Circuit) -> None:
        _, OpType = _require_pytket()

        has_data_meas = any(
            cmd.op.type == OpType.Measure
            and cmd.bits
            and not cmd.bits[0].reg_name.startswith(_ANCILLARY_CREG_PREFIXES)
            for cmd in tk_circ.get_commands()
        )
        if has_data_meas:
            return

        data_qs = [q for q in tk_circ.qubits if q.reg_name != "qec_anc"]
        if len(data_qs) == tk_circ.n_qubits:
            tk_circ.measure_all()
        elif data_qs:
            existing_cregs = {b.reg_name for b in tk_circ.bits}
            reg_name = "final_meas"
            idx = 1
            while reg_name in existing_cregs:
                reg_name = f"final_meas_{idx}"
                idx += 1
            c_reg = tk_circ.add_c_register(reg_name, len(data_qs))
            for i, dq in enumerate(data_qs):
                tk_circ.Measure(dq, c_reg[i])

    def submit_to_hardware(
        self,
        compile_result: Dict[str, Any],
        backend: Optional[Any] = None,
        shots: Union[int, Sequence[int]] = 1024,
        braket_device_arn: Optional[str] = None,
        braket_s3_folder: Optional[Tuple[str, str]] = None,
        sampler: Optional[Any] = None,
        append_measurements: bool = True,
        fire_opal_mode: Optional[str] = None,
        fire_opal_kwargs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Submits precompiled circuit(s) directly from the buyer's environment
        to quantum hardware using the buyer's own credentials.
        """
        if fire_opal_mode is not None:
            fo_kwargs = dict(fire_opal_kwargs or {})
            fo_kwargs.setdefault("shots", int(shots) if isinstance(shots, int) else sum(shots))
            fo_kwargs.setdefault("append_measurements", append_measurements)
            if "backend_name" not in fo_kwargs and backend is not None:
                b_name = getattr(backend, "name", None)
                fo_kwargs["backend_name"] = b_name() if callable(b_name) else b_name
            return self.submit_to_fire_opal(
                compile_result=compile_result,
                mode=fire_opal_mode,
                **fo_kwargs,
            )

        compiled_obj = self.deserialize_result(compile_result, hydrate_ensemble=True)
        diagnostics = compile_result.get("diagnostics") or {}
        metadata = compile_result.get("metadata") or {}
        mitigation_level = int(metadata.get("mitigation_level", 1))
        is_tket_single = _is_pytket_circuit(compiled_obj)
        is_tket_list = (
            isinstance(compiled_obj, list)
            and bool(compiled_obj)
            and _is_pytket_circuit(compiled_obj[0])
        )

        # --- Path 1: Amazon Braket ---
        if braket_device_arn is not None:
            if is_tket_single or is_tket_list:
                tk_list = [compiled_obj.copy()] if is_tket_single else [c.copy() for c in compiled_obj]
                if append_measurements:
                    for tk_c in tk_list:
                        self._ensure_tket_data_measurements(tk_c)
                try:
                    from pytket.extensions.braket import BraketBackend
                except ImportError as exc:
                    raise ImportError(
                        "Install pytket-braket to submit PyTKET circuits to Amazon Braket: "
                        "pip install pytket-braket"
                    ) from exc

                braket_backend = BraketBackend.from_arn(
                    braket_device_arn,
                    s3_bucket=braket_s3_folder[0] if braket_s3_folder else None,
                    s3_prefix=braket_s3_folder[1] if braket_s3_folder else None,
                )
                if is_tket_single:
                    n_s = int(shots) if isinstance(shots, int) else int(shots[0])
                    handle = braket_backend.process_circuit(tk_list[0], n_shots=n_s)
                    return {
                        "provider": "amazon_braket",
                        "device_arn": braket_device_arn,
                        "handle": handle,
                        "backend": braket_backend,
                        "compiled_circuit": tk_list[0],
                    }
                shot_seq = (
                    [int(shots)] * len(tk_list)
                    if isinstance(shots, int)
                    else [int(s) for s in shots]
                )
                handles = [
                    braket_backend.process_circuit(c, n_shots=s)
                    for c, s in zip(tk_list, shot_seq)
                ]
                return {
                    "provider": "amazon_braket",
                    "device_arn": braket_device_arn,
                    "handles": handles,
                    "backend": braket_backend,
                    "compiled_circuits": tk_list,
                    "shots_per_kernel": shot_seq,
                    "circuit_signs": metadata.get("circuit_signs", [1] * len(tk_list)),
                    "kernel_weights": metadata.get("kernel_weights"),
                    "gamma": metadata.get("gamma", 1.0),
                }
            else:
                try:
                    from qiskit_braket_provider import BraketProvider
                except ImportError as exc:
                    raise ImportError(
                        "Install qiskit-braket-provider to submit Qiskit circuits to Amazon Braket: "
                        "pip install qiskit-braket-provider"
                    ) from exc
                provider = BraketProvider()
                braket_backend = provider.get_backend(arn=braket_device_arn)
                job = braket_backend.run(compiled_obj, shots=int(shots))
                return {
                    "provider": "amazon_braket",
                    "device_arn": braket_device_arn,
                    "job": job,
                    "compiled_circuit": compiled_obj,
                }

        if backend is None and sampler is None:
            raise ValueError(
                "Provide a Quantinuum/IBM `backend`, a Qiskit `sampler`, "
                "`braket_device_arn`, or `fire_opal_mode`."
            )

        # --- Path 2: Quantinuum Native PyTKET Backend (H1 / H2 / Helios via QNexus) ---
        if is_tket_single or is_tket_list:
            tk_list = [compiled_obj.copy()] if is_tket_single else [c.copy() for c in compiled_obj]
            if append_measurements:
                for tk_c in tk_list:
                    self._ensure_tket_data_measurements(tk_c)
            if not (hasattr(backend, "process_circuit") or hasattr(backend, "process_circuits")):
                raise ValueError(
                    "Quantinuum submission expects a PyTKET backend supporting "
                    "process_circuit() or process_circuits()."
                )
            if is_tket_single:
                n_s = int(shots) if isinstance(shots, int) else int(shots[0])
                handle = backend.process_circuit(tk_list[0], n_shots=n_s)
                return {
                    "provider": "quantinuum_pytket",
                    "handle": handle,
                    "compiled_circuit": tk_list[0],
                }
            shot_seq = (
                [int(shots)] * len(tk_list)
                if isinstance(shots, int)
                else [int(s) for s in shots]
            )
            if len(shot_seq) != len(tk_list):
                raise ValueError(
                    f"shots sequence length ({len(shot_seq)}) must match kernel count ({len(tk_list)})."
                )
            if hasattr(backend, "process_circuits"):
                handles = backend.process_circuits(tk_list, n_shots=shot_seq)
            else:
                handles = [
                    backend.process_circuit(c, n_shots=s)
                    for c, s in zip(tk_list, shot_seq)
                ]
            return {
                "provider": "quantinuum_pytket",
                "handles": handles,
                "compiled_circuits": tk_list,
                "shots_per_kernel": shot_seq,
                "circuit_signs": metadata.get("circuit_signs", [1] * len(tk_list)),
                "kernel_weights": metadata.get("kernel_weights"),
                "gamma": metadata.get("gamma", 1.0),
            }

        # --- Path 3: IBM Quantum / Qiskit Backend or Qiskit Runtime SamplerV2 ---
        circuits = compiled_obj if isinstance(compiled_obj, list) else [compiled_obj]
        preserve_lock = (
            mitigation_level in (3, 4)
            or bool(diagnostics.get("spacetime_verifier"))
        )
        final_layout = diagnostics.get("final_layout")

        isa_circuits = (
            [
                ISAComplianceWrapper.apply_final_isa(
                    circuit=c,
                    backend=backend,
                    append_measurements=append_measurements,
                    preserve_spacetime_lock=preserve_lock,
                    fallback_layout=final_layout,
                )
                for c in circuits
            ]
            if backend is not None
            else circuits
        )

        n_shots_ibm = int(shots) if isinstance(shots, int) else int(shots[0])
        if sampler is not None:
            job = sampler.run(isa_circuits, shots=n_shots_ibm)
            return {
                "provider": "ibm_runtime_sampler",
                "job": job,
                "isa_circuits": isa_circuits,
                "circuit_signs": metadata.get("circuit_signs", [1]),
                "kernel_weights": metadata.get("kernel_weights"),
                "gamma": metadata.get("gamma", 1.0),
            }

        job = backend.run(isa_circuits, shots=n_shots_ibm)
        return {
            "provider": "ibm_backend",
            "job": job,
            "isa_circuits": isa_circuits,
            "circuit_signs": metadata.get("circuit_signs", [1]),
            "kernel_weights": metadata.get("kernel_weights"),
            "gamma": metadata.get("gamma", 1.0),
        }

    def compile_and_run(
        self,
        target: Union[Circuit, QuantumCircuit, Dict],
        target_hardware: str = "quantinuum_h1",
        backend: Optional[Any] = None,
        shots: Union[int, Sequence[int]] = 1024,
        braket_device_arn: Optional[str] = None,
        braket_s3_folder: Optional[Tuple[str, str]] = None,
        sampler: Optional[Any] = None,
        calibration: Optional[Dict[str, Any]] = None,
        fire_opal_mode: Optional[str] = None,
        fire_opal_kwargs: Optional[Dict[str, Any]] = None,
        enable_clifford_doping: bool = False,
        enable_spacetime: bool = False,
        enable_quantinuum_qec: bool = False,
        enable_quantinuum_steane: bool = False,
        doping_kwargs: Optional[Dict[str, Any]] = None,
        spacetime_kwargs: Optional[Dict[str, Any]] = None,
        quantinuum_qec_kwargs: Optional[Dict[str, Any]] = None,
        quantinuum_steane_kwargs: Optional[Dict[str, Any]] = None,
        **compile_kwargs: Any,
    ) -> Dict[str, Any]:
        compile_calibration = calibration
        effective_compile_kwargs = dict(compile_kwargs)

        if fire_opal_mode is not None:
            if (
                enable_clifford_doping
                or enable_spacetime
                or enable_quantinuum_qec
                or enable_quantinuum_steane
            ):
                raise ValueError(
                    "enable_clifford_doping, enable_spacetime, enable_quantinuum_qec, "
                    "and enable_quantinuum_steane cannot be combined with "
                    f"fire_opal_mode='{fire_opal_mode}'. Fire Opal handles runtime error "
                    "suppression directly."
                )
            req_pass = effective_compile_kwargs.get("routing_pass")
            if req_pass in self.EXPERIMENTAL_ROUTING_PASSES:
                raise ValueError(
                    f"routing_pass='{req_pass}' is incompatible with "
                    f"fire_opal_mode='{fire_opal_mode}'. Fire Opal handles runtime "
                    "error suppression; omit routing_pass or use 'single'."
                )
            effective_compile_kwargs["routing_pass"] = "single"
            is_quantinuum = self._is_quantinuum_target(target_hardware)

            if not is_quantinuum:
                if compile_calibration is None and _is_qiskit_circuit(target):
                    logical_cmap = self._build_logical_coupling_map(target)
                    if logical_cmap:
                        compile_calibration = {"coupling_map": logical_cmap}

        if (
            enable_clifford_doping
            or enable_spacetime
            or enable_quantinuum_qec
            or enable_quantinuum_steane
        ):
            compile_result = self.compile_with_verification(
                target=target,
                target_hardware=target_hardware,
                enable_clifford_doping=enable_clifford_doping,
                enable_spacetime=enable_spacetime,
                enable_quantinuum_qec=enable_quantinuum_qec,
                enable_quantinuum_steane=enable_quantinuum_steane,
                doping_kwargs=doping_kwargs,
                spacetime_kwargs=spacetime_kwargs,
                quantinuum_qec_kwargs=quantinuum_qec_kwargs,
                quantinuum_steane_kwargs=quantinuum_steane_kwargs,
                calibration=compile_calibration,
                backend=backend,
                **effective_compile_kwargs,
            )
        else:
            compile_result = self.compile(
                target=target,
                target_hardware=target_hardware,
                calibration=compile_calibration,
                backend=(
                    None
                    if (fire_opal_mode is not None and compile_calibration is not None)
                    else backend
                ),
                **effective_compile_kwargs,
            )

        submission = self.submit_to_hardware(
            compile_result=compile_result,
            backend=backend,
            shots=shots,
            braket_device_arn=braket_device_arn,
            braket_s3_folder=braket_s3_folder,
            sampler=sampler,
            fire_opal_mode=fire_opal_mode,
            fire_opal_kwargs=fire_opal_kwargs,
        )
        return {
            "compile_result": compile_result,
            "submission": submission,
        }

    def _poll_result(self, task_id: str, poll_interval: int = 2) -> Dict[str, Any]:
        requests = _require_requests()
        while True:
            response = requests.get(
                f"{self.base_url}/v1/tasks/{task_id}", headers=self.headers
            )
            if response.status_code != 200:
                raise RuntimeError(
                    f"API Polling Error {response.status_code}: {response.text}"
                )
            result = response.json()
            if result.get("status") == "completed":
                inner = result.get("result", {})
                if inner.get("status") in ("ERROR", "COMPILER_FAULT"):
                    raise RuntimeError(f"Worker Compilation Error: {inner}")
                return inner
            elif result.get("status") == "failed":
                raise RuntimeError(f"Task Failed: {result.get('error')}")
            time.sleep(poll_interval)

    # =========================================================================
    # TELEMETRY & METRICS SUMMARY
    # =========================================================================

    def get_metrics(
        self,
        compile_result: Dict[str, Any],
        target: Optional[Union[QuantumCircuit, Circuit]] = None,
    ) -> Dict[str, Any]:
        tk_circuits: Optional[List[Circuit]] = None
        circuits: Optional[List[QuantumCircuit]] = None
        diagnostics = compile_result.get("diagnostics") or {}
        metadata = compile_result.get("metadata") or {}
        mitigation_level = metadata.get("mitigation_level", 1)
        manifest = metadata.get("qpd_patch_manifest")
        doping_info = diagnostics.get("clifford_doping") or {}
        spacetime_info = diagnostics.get("spacetime_verifier") or {}
        quantinuum_qec_info = diagnostics.get("quantinuum_qec") or {}
        iceberg_info = quantinuum_qec_info.get("iceberg") or {}
        steane_info = diagnostics.get("quantinuum_steane") or {}
        steane_doping_info = diagnostics.get("steane_clifford_doping") or {}

        if "optimized_qiskit_qpy" in compile_result:
            circuits = self._deserialize_qpy(compile_result["optimized_qiskit_qpy"])
        elif "optimized_circuit_dicts" in compile_result:
            CircuitCls, OpType = _require_pytket()
            tk_circuits = [
                CircuitCls.from_dict(d) for d in compile_result["optimized_circuit_dicts"]
            ]
        elif "optimized_circuit_dict" in compile_result:
            CircuitCls, OpType = _require_pytket()
            tk_circuits = [CircuitCls.from_dict(compile_result["optimized_circuit_dict"])]
        else:
            raise ValueError(
                "compile_result missing optimized_qiskit_qpy, optimized_circuit_dict, "
                "or optimized_circuit_dicts."
            )

        if tk_circuits is not None:
            ensemble_size = len(tk_circuits)
            depths = [int(c.depth()) for c in tk_circuits]
            two_q_depths = [int(c.depth_2q()) for c in tk_circuits]
            zz_counts = [int(c.n_gates_of_type(OpType.ZZPhase)) for c in tk_circuits]
            two_q_counts = [
                int(
                    sum(
                        1
                        for cmd in c.get_commands()
                        if len(cmd.qubits) == 2 and cmd.op.type != OpType.Barrier
                    )
                )
                for c in tk_circuits
            ]
            avg_depth: Union[int, float] = (
                round(float(np.mean(depths)), 1) if ensemble_size > 1 else depths[0]
            )
            avg_2q_depth: Union[int, float] = (
                round(float(np.mean(two_q_depths)), 1)
                if ensemble_size > 1
                else two_q_depths[0]
            )
            avg_2q: Union[int, float] = (
                round(float(np.mean(two_q_counts)), 1)
                if ensemble_size > 1
                else two_q_counts[0]
            )
            zzphase_count: Union[int, float] = (
                round(float(np.mean(zz_counts)), 1)
                if ensemble_size > 1
                else zz_counts[0]
            )
            syndrome_ops = sum(
                1
                for b in tk_circuits[0].bits
                if b.reg_name.startswith(_ANCILLARY_CREG_PREFIXES)
            )
        else:
            assert circuits is not None
            isa_circuit = circuits[0]
            ensemble_size = (
                int(manifest.get("num_kernels", len(circuits)))
                if isinstance(manifest, dict) and not manifest.get("hydrated", False)
                else len(circuits)
            )
            depths = [c.depth() for c in circuits]
            two_q_depths = [self._two_qubit_depth(c) for c in circuits]
            two_q_counts = [self._count_two_qubit_gates(c) for c in circuits]
            zzphase_count = int(dict(isa_circuit.count_ops()).get("rzz", 0))

            avg_depth = (
                round(float(np.mean(depths)), 1)
                if len(circuits) > 1
                else int(depths[0])
            )
            avg_2q_depth = (
                round(float(np.mean(two_q_depths)), 1)
                if len(circuits) > 1
                else int(two_q_depths[0])
            )
            avg_2q = (
                round(float(np.mean(two_q_counts)), 1)
                if len(circuits) > 1
                else int(two_q_counts[0])
            )
            syndrome_ops = sum(
                len(reg)
                for reg in isa_circuit.cregs
                if reg.name.startswith(_ANCILLARY_CREG_PREFIXES)
            )

        math_fidelity: Union[float, str] = diagnostics.get("estimated_fidelity", "N/A")
        if (
            math_fidelity == "N/A"
            and target is not None
            and ensemble_size == 1
            and syndrome_ops == 0
        ):
            try:
                if tk_circuits is not None:
                    if _is_pytket_circuit(target):
                        math_fidelity = self._compute_pytket_statevector_fidelity(
                            target_tk=target,
                            compiled_tk=tk_circuits[0],
                        )
                    else:
                        _, tk_to_qiskit = _require_pytket_qiskit()
                        tk_eval = tk_circuits[0].copy()
                        tk_eval.replace_implicit_wire_swaps()
                        eval_qc = tk_to_qiskit(tk_eval)
                        math_fidelity = self._compute_layout_aware_fidelity(
                            target_qc=target,
                            compiled_qc=eval_qc,
                            final_layout=None,
                            virtual_mapping=None,
                        )
                else:
                    assert circuits is not None
                    if _is_pytket_circuit(target):
                        _, tk_to_qiskit = _require_pytket_qiskit()
                        t_copy = target.copy()
                        t_copy.replace_implicit_wire_swaps()
                        target_qc = tk_to_qiskit(t_copy)
                    else:
                        target_qc = target

                    math_fidelity = self._compute_layout_aware_fidelity(
                        target_qc=target_qc,
                        compiled_qc=circuits[0],
                        final_layout=diagnostics.get("final_layout"),
                        virtual_mapping=compile_result.get("virtual_mapping"),
                    )
            except Exception:
                pass

        sym_checks_count = (
            len(spacetime_info.get("symmetry_checks", []))
            + len(quantinuum_qec_info.get("symmetry_checks", []))
        )
        heralded_qubits = list(
            quantinuum_qec_info.get("heralded_leakage_qubits")
            or steane_info.get("heralded_leakage_qubits")
            or []
        )
        dd_pulses = int(quantinuum_qec_info.get("dd_pulses_inserted", 0)) + int(
            steane_info.get("dd_pulses_inserted", 0)
        )

        return {
            "target_hardware": diagnostics.get("target_hardware"),
            "rosetta_tier": diagnostics.get("rosetta_tier"),
            "physical_depth": avg_depth,
            "2_qubit_depth": avg_2q_depth,
            "2_qubit_gates": avg_2q,
            "zzphase_gates": zzphase_count,
            "zzphase_fidelity_used": diagnostics.get("zzphase_fidelity_used"),
            "compressed_2q_gates": int(
                diagnostics.get(
                    "compressed_2q_gates", diagnostics.get("pruned_2q_gates", 0)
                )
            ),
            "operator_error_bound": float(
                diagnostics.get(
                    "operator_error_bound",
                    diagnostics.get("spectral_error_bound", 0.0),
                )
            ),
            "error_budget_exhausted": bool(
                diagnostics.get("error_budget_exhausted", False)
            ),
            "hw_angle_floor_active": bool(
                diagnostics.get("hw_angle_floor_active", False)
            ),
            "hw_floored_gates": int(diagnostics.get("hw_floored_gates", 0)),
            "hw_angle_floor_error_bound": float(
                diagnostics.get("hw_angle_floor_error_bound", 0.0)
            ),
            "fidelity_score": math_fidelity,
            "mitigation_level": mitigation_level,
            "ensemble_size": ensemble_size,
            "gamma": metadata.get("gamma", 1.0),
            "doping_strategy": doping_info.get("strategy") or steane_doping_info.get("strategy"),
            "doped_gates": int(
                doping_info.get("doped_gates", steane_doping_info.get("doped_gates", 0))
            ),
            "syndrome_measurements": syndrome_ops,
            "symmetry_checks": sym_checks_count,
            "spectator_qubits": list(spacetime_info.get("spectator_qubits", [])),
            "spacetime_calibration_aware": bool(
                spacetime_info.get("calibration_aware", False)
            ),
            "quantinuum_qec_mode": quantinuum_qec_info.get("active_mode"),
            "leakage_checks": int(quantinuum_qec_info.get("leakage_checks", 0)),
            "heralded_leakage_qubits": heralded_qubits,
            "iceberg_encoded": bool(iceberg_info.get("encoded", False)),
            "iceberg_syndrome_rounds": int(
                iceberg_info.get("syndrome_rounds", 0)
            ),
            "steane_encoded": bool(steane_info.get("encoded", False)),
            "steane_logical_qubits": int(steane_info.get("logical_qubits", 0)),
            "steane_total_physical_qubits": int(
                steane_info.get("total_physical_qubits", 0)
            ),
            "steane_qec_rounds": int(steane_info.get("qec_rounds", 0)),
            "steane_logical_doping_active": bool(steane_doping_info),
            "dd_pulses_inserted": dd_pulses,
        }
