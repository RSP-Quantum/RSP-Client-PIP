# Rosetta Precompiler

**By RSP Quantum**

A hardware-aware quantum precompiler with formal equivalence verification, deployed privately inside your AWS account via **Amazon SageMaker AI (AWS Marketplace)**. Engineered for utility-scale physical circuit compilation across planar superconducting (**IBM Heavy-Hex**), 4-connected square-lattice (**IBM Nighthawk r2 / r3**), and all-to-all trapped-ion (**Quantinuum H1, H2, and Helios**) architectures.

**Featured Enterprise Capability — Standalone Classical Pre-Solver & Pre-QPU Triage:** Available exclusively in the Enterprise Edition, Rosetta's standalone pre-solving pass runs strictly upstream of hardware compilation across both IBM (Qiskit) and Quantinuum (PyTKET) workloads. Before spending QPU credits or waiting in hardware queues, it evaluates target observables under configurable analytical accuracy guardrails against the ideal circuit specification and either **returns an auditable classical solution on-host at `$0` QPU spend** (expectation values, weighted Hamiltonian energies, single-qubit measurement marginals, and deterministic SHA-256 receipts) or **fails fast to route genuinely hard or dynamic workloads directly to quantum hardware**.

For workloads routed to quantum hardware, Rosetta Precompiler operates strictly at the **precompilation and circuit-preparation layer**, combining proprietary structure-aware algebraic optimization, fidelity-budgeted **Rosetta Core Compression**, and hardware-native gate-set compilation (`{ecr, cz, rz, sx, x}` on IBM Heavy-Hex; `{cz, rzz, rx, rz, sx, x}` on IBM Nighthawk; `{ZZPhase, PhasedX, Rz}` on Quantinuum), with server-side pre-solving, verification, mitigation, and QEC modules licensed by tier:
* **Standalone Classical Pre-Solver & Pre-QPU Triage Pass *(Enterprise License Only)*:** Server-side pre-compilation evaluation and classical solver module delivering certified classical solutions (against the ideal circuit specification) at `$0` QPU spend or sub-2 ms dynamic-circuit QPU routing.
* **Core Precompiler (All Tiers):** Lossless compilation across IBM Heavy-Hex, IBM Nighthawk r2/r3, and Quantinuum H1/H2/Helios, plus Q-CTRL Fire Opal and Amazon Braket handoff.
* **IBM Verification, Mitigation & Quantinuum QED/Suppression *(Annual & Enterprise Licenses Only)*:** Server-side **IBM Spacetime Verification & Spectator Telemetry**, **IBM Clifford Doping**, and **Quantinuum QCCD Leakage Detection/Heralding, All-to-All Stabilizer Checks, Iceberg QED & Idle-Data Dynamical Decoupling** inside your private SageMaker container.
* **Quantinuum Distance-3 Fault-Tolerant QEC *(Enterprise License Only)*:** Server-side **`[[7, 1, 3]]` Steane Distance-3 Compiler, Offline Flag-Aware Decoder & Logical Clifford Doping Bridge**.

Designed to complement downstream runtime error suppression and mitigation stacks—including **Q-CTRL Fire Opal** *(built-in SDK handoff)*, **IBM Qiskit Runtime** (DD, Pauli twirling, TREX, ZNE, PEA), **Qedma QESEM**, **Algorithmiq TEM**, **Quantum Elements Orbit**, **Mitiq**, **Quantinuum Qermit**, and **Keysight True-Q**—as well as real-time hardware QEC decoders.

> **Verification Scope & Hardware Reality Disclosure:** Formal equivalence checks, exact statevector audits, stabilizer/DEM verifications, noisy Aer simulations, and Classical Pre-Solver analytical error bounds validate circuit compilation and observable accuracy against ideal mathematical specifications and simulated noise models. Live QPU execution remains subject to physical hardware noise, calibration drift, crosstalk, and SPAM errors; real-world results will vary by device state and workload.
>
> **Executive Benchmark Dossier:** Download the full technical evaluation summary (Enterprise Classical Pre-Solver, IBM Nighthawk r2/r3, IBM Heavy-Hex, Quantinuum H2, and Helios) at [https://rsp-quantum.com/benchmarks](https://rsp-quantum.com/benchmarks).

---

## Licensing Tiers & Feature Availability

| Capability | Pay-As-You-Go | Annual License | Enterprise License |
| :--- | :---: | :---: | :---: |
| **Core Precompiler** (IBM Heavy-Hex, Nighthawk r2/r3, Quantinuum H1/H2/Helios) | Included | Included | Included |
| **Rosetta Core Compression & Helios Angle-Floor Enforcement** | Included | Included | Included |
| **Q-CTRL Fire Opal & Amazon Braket Handoff** | Included | Included | Included |
| **Real-Time Endpoints** *(60 s standard / 8 min streaming, up to 25 MB)* | Included | Included | Included |
| **Batch Transform** *(up to 60 min / 100 MB)* | Optional *(see AWS Marketplace pricing)* | Included | Included |
| **IBM Spacetime Verification & Clifford Doping** | — | Included | Included |
| **Quantinuum QCCD QED, Iceberg `[[k+2, k, 2]]` & Idle-Data DD** | — | Included | Included |
| **Quantinuum Distance-3 `[[7, 1, 3]]` Steane QEC & Offline Decoder** | — | — | Included |
| **Standalone Classical Pre-Solver & Pre-QPU Triage Pass** | — | — | Included |

> **Full-Feature Private Evaluation Trials:** Public Pay-As-You-Go deployments include the Core Precompiler only. Organizations evaluating IBM Verification/Clifford Doping, Quantinuum QED/Iceberg, Distance-3 Steane QEC, or the Standalone Enterprise Classical Pre-Solver can request a time-boxed **AWS Marketplace Private Evaluation Offer** to test the full Annual or Enterprise feature set privately inside their own AWS account. Contact [Jallen@rspquantum.com](mailto:Jallen@rspquantum.com) with your AWS Account ID to enable an evaluation.

---

## Supported Hardware Profiles

| Target Key | Architecture | Qubits / Topology | Native Gate Set | Capabilities |
| :--- | :--- | :--- | :--- | :--- |
| **`ibm_heavy_hex`** | IBM Heavy-Hex | Dynamic Heavy-Hex lattice (156Q Heron) | `ecr`, `cz`, `rz`, `sx`, `x` | SWAP-free GHZ synthesis, adaptive planar routing, $\Delta_{\text{op}}$-budgeted core compression; Spacetime Verification & Clifford Doping *(Annual/Enterprise)*; Classical Pre-Solver *(Enterprise)* |
| **`ibm_nighthawk_r2`** | IBM Nighthawk r2 | 120Q (`10×12` 4-connected grid) | `cz`, `rzz`, `rx`, `rz`, `sx`, `x` | Native fractional `rzz`/`rx`, zero-SWAP grid embedding; Spacetime Verification & native Clifford Doping *(Annual/Enterprise)*; Classical Pre-Solver *(Enterprise)* |
| **`ibm_nighthawk_r3`** | IBM Nighthawk r3 | 520Q (`20×26` 4-connected grid) | `cz`, `rzz`, `rx`, `rz`, `sx`, `x` | Utility-scale 4-connected square-lattice routing, dynamic QEC-circuit safety; Spacetime Verification & Clifford Doping *(Annual/Enterprise)*; Classical Pre-Solver *(Enterprise)* |
| **`quantinuum_h1`** | Quantinuum H1 | 20Q all-to-all (5 gate zones) | `ZZPhase`, `PhasedX`, `Rz` | Noise-aware native 2Q synthesis, log-depth GHZ; QCCD QED/Iceberg/DD *(Annual/Enterprise)*; `2L → 16P` Steane `[[7, 1, 3]]` QEC & Classical Pre-Solver *(Enterprise)* |
| **`quantinuum_h2`** | Quantinuum H2 | 56Q all-to-all (4 gate zones) | `ZZPhase`, `PhasedX`, `Rz` | Noise-aware native 2Q synthesis, log-depth GHZ, 56Q capacity warnings; `52L → 56P` Iceberg QED *(Annual/Enterprise)*; `7L → 51P` Steane `[[7, 1, 3]]` QEC & Classical Pre-Solver *(Enterprise)* |
| **`quantinuum_helios`** | Quantinuum Helios | 98Q all-to-all (8 gate zones / 4 parallel 2Q) | `ZZPhase`, `PhasedX`, `Rz` | Calibrated default 2Q fidelity, strict lossless lock (`epsilon <= 0.0`), hardware angle-floor enforcement; native leakage heralding & `94L → 98P` Iceberg QED *(Annual/Enterprise)*; `13L → 93P` Steane `[[7, 1, 3]]` QEC & Classical Pre-Solver *(Enterprise)* |

*(Target aliases `"h1"`, `"h2"`, `"helios"`, `"helios-1"`, `"nighthawk"`, `"nighthawk_r2"`, `"nighthawk_r3"`, `"ibm_heron"`, and `"heavy_hex"` are also accepted.)*

---

## Core Architecture & Capabilities

### Standalone Classical Pre-Solver & Pre-QPU Triage Pass *(Enterprise License Only)*
Operates strictly **upstream of compilation** inside your private Enterprise SageMaker AI container with zero coupling to compiler backends:

* **Full Classical Solutions Without QPU Submission (`output_full_solution=True`):** Evaluates target observables on-host under strict analytical accuracy guardrails against the ideal circuit specification, returning finished multi-observable expectation values, weighted Hamiltonian energies (`mode="combined"` or `"per_term"`), and single-qubit measurement probability marginals from 20Q up to **520Q (`ibm_nighthawk_r3`)** with **$0 QPU spend**. Set `output_full_solution=False` to operate purely as a lightweight pre-compilation triage gate.
* **High-Throughput Native Execution Engine:** Uses a compiled native execution engine with deterministic tie-breaking for bit-reproducible receipts, multi-core `max_workers` scaling across multi-observable marginals and per-term Hamiltonians, stable resident memory across repeated high-budget runs, and automatic software fallback if the native accelerator is unavailable.
* **Cross-Platform Native Gate & Dynamic-Circuit Safety:** Natively accepts both Qiskit (IBM Heavy-Hex / Nighthawk r2 / Nighthawk r3) and PyTKET (Quantinuum H1 / H2 / Helios) circuits, including native multi-qubit entanglers and PyTKET box constructs. Dynamic mid-circuit operations (mid-circuit measurement reuse, active resets, conditional feed-forward, and WASM calls) are detected immediately and routed straight to `ROUTE_TO_QPU` (**`0.19 ms`** IBM / **`1.72 ms`** Helios) to avoid wasted classical compute.
* **Tightened Analytical Bounds & Five Enterprise Policy Presets:** Every evaluation emits RMS ($L_2$) estimates, tightened analytical spectral error bounds (outperforming conservative legacy $L_1$ bounds by **`1.58×–1.85×`** across utility-scale benchmarks), outward-rounded certified intervals, a deterministic SHA-256 receipt, and optional JSONL FinOps QPU-savings logs:
  * `exact_only` — zero-approximation mode; solves classically only when exact within floating-point precision.
  * `strict_provable` — compliance mode enforcing tightened analytical spectral error ceilings before allowing classical short-circuiting.
  * `certified_balanced` — default production preset balancing classical coverage, accuracy bounds, and latency.
  * `qpu_cost_saver` — expanded classical precision budget designed to avoid unnecessary QPU shots on H2, Helios, and Nighthawk.
  * `shadow_audit` — enterprise onboarding mode that computes and logs classical solutions and estimated QPU savings while still forwarding workloads to hardware for live comparison.
* **SageMaker Deployment Timing Controls:** Runs unbounded by default for SageMaker Asynchronous Inference and Batch Transform jobs; configure `ROSETTA_MAX_REQUEST_SECONDS` (e.g., `52` s) on Real-Time endpoints to support graceful HTTP 200 `ROUTE_TO_QPU` handoffs ahead of AWS's 60 s gateway limit.

### IBM Nighthawk Pipeline (`ibm_nighthawk_r2` & `ibm_nighthawk_r3`)
* **Native 4-Connected Square-Lattice Topology:** Compiles directly onto exact `10×12` (120Q) and `20×26` (520Q) 2D square grids (or a live buyer-supplied coupling map), with automatic topology scaling for larger circuit widths.
* **Native Fractional Gate Support (`cz`, `rzz`, `rx`):** Preserves hardware-native fractional `rzz` and `rx` rotations for lower 2Q gate counts and shallower circuit depth.
* **Zero-SWAP Grid Optimization & Adaptive Planar Routing:** Preserves zero-SWAP embeddings on grid-native workloads (such as 2D Trotterized Ising, 1D TFIM, and planar syndrome circuits) while scaling cleanly to utility-scale non-planar workloads.
* **Dynamic QEC-Circuit Safety:** Preserves mid-circuit measurements, active resets, and conditional feed-forward control flow across utility-scale widths (500Q+ on Nighthawk r3).

### Quantinuum H-Series & Helios Pipeline (`quantinuum_h1`, `quantinuum_h2`, `quantinuum_helios`)
* **Noise-Aware Native `{ZZPhase, PhasedX, Rz}` Synthesis:** Eliminates the 2× entangling-gate inflation of standard CX-based compilation using calibration-aware native two-qubit optimization.
* **Helios 98Q Profile & Lossless Fidelity Safeguards:** Supports Quantinuum Helios (98 qubits, 8 gate zones / 4 parallel 2Q zones). On strictly lossless compilations (`epsilon <= 0.0`), Rosetta enforces end-to-end IEEE-754 rotation precision to avoid silent small-angle truncation.
* **Deterministic Hardware Angle-Floor Enforcement:** Set `enforce_hw_angle_floor=True` to deterministically prune rotations below Helios control-system minimums while folding their exact analytical error bound directly into the reported `operator_error_bound` metric.
* **Verified Logarithmic-Depth GHZ Synthesis:** Compiles $N$-qubit GHZ circuits to logarithmic logical two-qubit depth (`56Q H2 GHZ` in **2Q depth 6**; `98Q Helios GHZ` in **2Q depth 7**; `1,000Q GHZ` in **2Q depth 10**), saturating Helios's parallel 2Q gate zones and verified via stabilizer equivalence checks.
* **Fidelity-Budgeted Rosetta Core Compression:** Controlled via `epsilon` (strictly lossless at `epsilon=0.0`) with deterministic analytical operator-norm error budgeting (`max_operator_error`).
* **Utility-Scale Scalability & Dynamic Circuit Safety:** Scales compilation to full chip width while preserving mid-circuit measurements, active resets, and classical conditionals.

### IBM Heavy-Hex Pipeline (`ibm_heavy_hex`) & Planar Routing Modes
* **Topology-Aware GHZ Synthesis:** Compiles GHZ circuits onto SWAP-free layouts tailored to the Heavy-Hex lattice (`1,000Q GHZ` in **402 ms server time / 0.67 s E2E** at 2Q depth 57).
* **Two Production Planar Routing Modes:**

| `routing_pass` | Scope | Profile | Best For |
| :---: | :---: | :--- | :--- |
| **`"single"`** | Any width (up to 520Q+) | High-throughput planar routing | Maximum speed, utility-scale circuits, Nighthawk Clifford Doping, and Q-CTRL Fire Opal handoff |
| **`"double"`** | Mid-scale dense circuits | High-effort adaptive planar routing | Lowest 2Q gate count and 2Q depth on dense mid-scale workloads |

### Server-Side IBM Verification & Clifford Doping *(Annual & Enterprise Licenses Only)*
Executed privately inside your Amazon SageMaker AI container via `client.compile_with_verification(...)`, paired with lightweight shot post-selection and expectation recombination helpers in `RSPClient`:

* **Spacetime Verification:**
  * **Conflict-Free Qubit Allocation:** Enforces zero qubit conflicts and preserves `1.000000` ideal reduced-state fidelity in noiseless verification across routed circuits.
  * **Verified Commuting Parity Checks (`mode="symmetry"` / `"hybrid"`):** Inserts hardware-native commuting parity checks (automatically adapted to CZ or ECR backends) whenever circuit symmetries are formally verified or explicitly declared via `explicit_zz_symmetries`.
  * **In-Flight & Terminal Boundary Spectators (`mode="spectator"` / `"hybrid"`):** Schedules decoupled boundary spectator probes (`spectator_placement="inflight"` default, or `"terminal"`) for shot-level post-selection via `client.post_select_spacetime_counts()`.
  * **Optional Per-Compilation Calibration Scoring:** When a live `backend` or per-call `calibration` dictionary is supplied, Rosetta scores candidate ancillas and spectators using live noise metrics—steering away from degraded couplers and noisy readout qubits—with optional `max_ancilla_edge_error` and `max_readout_error` guardrails. When omitted, selection remains deterministic for reproducible SHA-256 receipts.
* **Clifford Doping:**
  * **Minimum-Overhead Quasi-Probability Decomposition (QPD):** Decomposes supported 1Q and Nighthawk native 2Q non-Clifford rotations under optional `max_doped_gates` and `max_gamma` ceilings.
  * **Exact & Deduplicated Sampling Modes:** Uses exact enumeration for shallow non-Clifford counts ($\le 1.89 \times 10^{-15}$ ideal recombination error) and deduplicated sampling at larger scale, with zero decomposition overhead on pure-Clifford inputs.
  * **Unified Composition:** Composing Clifford Doping ahead of Spacetime Verification unlocks verified parity checks across non-Clifford workloads, with unbiased expectation recombination.

### Server-Side Quantinuum QCCD QED, Iceberg & Idle-Data DD *(Annual & Enterprise Licenses Only)*
A trapped-ion-native post-compilation error-detection and suppression pass executed inside your private SageMaker container via `client.compile_with_verification(..., enable_quantinuum_qec=True)` with shot post-selection and logical decoding via `client.post_select_quantinuum_counts()`:

* **Leakage Detection & Helios Heralding (`mode="leakage"` / `"hybrid"`):** Supports native leakage-detection gadgets on H1/H2 and zero-ancilla native leakage heralding on Helios to filter leaked shots prior to readout.
* **All-to-All Disjoint Stabilizer Verification (`mode="symmetry"` / `"hybrid"`):** Schedules verified commuting Pauli stabilizer checks (or user-declared `explicit_symmetries`) exploiting all-to-all connectivity without planar SWAP overhead.
* **High-Rate Iceberg QED Encoding (`mode="iceberg"`):** Compiles native `{ZZPhase, PhasedX, Rz}` circuits into the distance-2 Iceberg error-detection code with automated syndrome verification and classical logical bitstring decoding—scaling to full chip capacity (`52L → 56P` on H2, `94L → 98P` on Helios).
* **Zero-Ancilla Idle-Data Dynamical Decoupling (`mode="dd"` / `"hybrid"`):** Inserts balanced native refocusing sequences without post-selection shot discard or extra qubit cost.

### Server-Side Quantinuum Distance-3 Steane QEC *(Enterprise License Only)*
Provides distance-3 fault-tolerant compilation and server-side offline error correction for Quantinuum H1 (`2L → 16P`), H2 (`7L → 51P`), and Helios (`13L → 93P`), invoked via `client.compile_with_verification(..., enable_quantinuum_steane=True)`, `client.decode_steane_counts()`, and `client.allocate_steane_shots()`:

* **Fault-Tolerant Encoding & Transversal Cliffords:** Compiles logical Clifford circuits into native `{ZZPhase, PhasedX, Rz}` with verified fault-tolerant state preparation and transversal logical Clifford gates requiring no lattice surgery.
* **Flag-Assisted Syndrome Extraction:** Schedules fault-tolerant stabilizer verification audited via Stim Detector Error Models to preserve circuit-level distance $d_{\text{eff}} = 3$ under standard circuit-level noise models, with support for Helios native leakage heralding and optional idle-data DD (`"cpmg"` / `"xy4"`).
* **Server-Side Offline Flag-Aware Decoder:** Actively corrects single-qubit and hook faults offline via `client.decode_steane_counts()` across PyTKET tuple counts, Qiskit/Aer bitstrings, or 2D Stim measurement arrays—correcting all **16,595/16,595** tested single-fault injections in simulation (0 observed logical errors in the simulated fault suite) and maintaining **`~99.1%`** post-prep shot retention across simulated repeated memory rounds.
* **Logical Clifford Doping Bridge:** Extends distance-3 fault-tolerant execution to shallow non-Clifford logical circuits without magic-state factories or real-time feed-forward, paired with optimized shot allocation (`client.allocate_steane_shots()`) and unbiased recombination (`client.recombine_qpd_expectation()`).

---

## Installation & Cloud Notebook Setup

### Python Client SDK Installation (Multi-Platform Lazy Imports)

`rsp_client.py` uses lazy imports so you only install the quantum SDK for your target platform. Install directly from GitHub (`v1.0.0`):

```bash
!pip install -U "rsp-quantum[ibm] @ git+https://github.com/RSP-Quantum/RSP-Client-PIP.git@v1.0.0"
# For Quantinuum targets:
# !pip install -U "rsp-quantum[quantinuum] @ git+https://github.com/RSP-Quantum/RSP-Client-PIP.git@v1.0.0"
!python -c "from rsp_client import RSPClient; print(RSPClient)"
```

### Cloud Notebook Environments (Amazon SageMaker Studio / Amazon Braket / JupyterLab)

Rosetta Precompiler runs entirely inside your private AWS account with no external network calls from the container.

#### 1. Amazon SageMaker Studio (Recommended)
1. Launch **JupyterLab** using the **Data Science 3.0** image (`Python 3 (ipykernel)`).
2. Confirm the Studio Space execution IAM role includes:
   * `sagemaker:InvokeEndpoint` (Real-Time endpoints, standard and streaming)
   * `sagemaker:CreateTransformJob` & `sagemaker:DescribeTransformJob` (Batch Transform)
   * `s3:PutObject` & `s3:GetObject` on your input/output bucket (Batch Transform)
3. Install the client SDK extra matching your hardware inside a notebook cell and verify the import:
   ```python
   !pip install -U "rsp-quantum[ibm] @ git+https://github.com/RSP-Quantum/RSP-Client-PIP.git@v1.0.0"
   !python -c "from rsp_client import RSPClient; print(RSPClient)"
   ```
4. Set your endpoint environment variable once per session:
   ```python
   import os
   os.environ["RSP_SAGEMAKER_ENDPOINT"] = "rosetta-precompiler-endpoint"
   ```

#### 2. Amazon Braket Managed Notebooks
1. Select the `conda_braket` kernel.
2. Attach `sagemaker:InvokeEndpoint` (and Batch Transform permissions if using `compile_batch()`) to your Braket notebook execution role.
3. Install with the matching SDK extra:
   ```python
   !pip install -U "rsp-quantum[ibm] @ git+https://github.com/RSP-Quantum/RSP-Client-PIP.git@v1.0.0"
   !python -c "from rsp_client import RSPClient; print(RSPClient)"
   ```
   Then compile on SageMaker and dispatch directly to Braket QPUs via `client.submit_to_hardware(..., braket_device_arn=...)`.

#### 3. External Notebooks (Local Jupyter / Google Colab)
Configure AWS credentials (`aws configure` or `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`) matching the region of your SageMaker endpoint (e.g., `us-west-1`), install via the `!pip install -U ...` cell above, then pass `aws_profile="..."` or `region_name="us-west-1"` to `RSPClient(...)`.

---

## Quick Start (Amazon SageMaker AI)

### 1. IBM Nighthawk r2 / r3 (`ibm_nighthawk_r2`, `ibm_nighthawk_r3`) & Heavy-Hex

```python
from qiskit import QuantumCircuit
from qiskit.circuit.library import QFTGate
from rsp_client import RSPClient

client = RSPClient(
    endpoint_name="rosetta-precompiler-endpoint",
    region_name="us-west-1",
)

qc = QuantumCircuit(100)
qc.append(QFTGate(100), range(100))
qc = qc.decompose()

result = client.compile(
    target=qc,
    target_hardware="ibm_nighthawk_r2",  # or "ibm_nighthawk_r3" (520Q) / "ibm_heavy_hex"
    routing_pass="single",
    epsilon=0.01,                        # Set epsilon=0.0 for strictly lossless compilation
    max_operator_error=0.01,             # Optional deterministic analytical error ceiling
    verify_digest=True,
)

compiled_qc = client.deserialize_result(result)
print(client.get_metrics(result))
```

### 2. Quantinuum H1 / H2 (`quantinuum_h2`) & Helios (`quantinuum_helios`)

```python
from pytket.circuit import Circuit
from rsp_client import RSPClient

client = RSPClient(
    endpoint_name="rosetta-precompiler-endpoint",
    region_name="us-west-1",
)

tk_circ = Circuit(16)
tk_circ.H(0)
for i in range(15):
    tk_circ.CX(i, i + 1)

# Strictly lossless compilation
lossless_res = client.compile(
    target=tk_circ,
    target_hardware="quantinuum_helios",  # Also supports "quantinuum_h1", "quantinuum_h2"
    epsilon=0.0,
    verify_digest=True,
)

# Error-budgeted approximate compilation with Helios angle-floor enforcement
approx_res = client.compile(
    target=tk_circ,
    target_hardware="quantinuum_helios",
    epsilon=0.01,
    max_operator_error=0.01,
    enforce_hw_angle_floor=True,
    verify_digest=True,
)

compiled_tk = client.deserialize_result(approx_res)
print(client.get_metrics(approx_res, target=tk_circ))
```

### 3. Enterprise Standalone Classical Pre-Solver *(Enterprise License Only)*

*Operates upstream of compilation on both Qiskit (IBM Heavy-Hex / Nighthawk r2 / Nighthawk r3) and PyTKET (Quantinuum H1 / H2 / Helios) circuits.*

```python
from rosetta_presolver import PreSolvePass

# Option A: Full classical Hamiltonian solve (no QPU submission when policy bounds are met)
presolver = PreSolvePass.from_policy(
    "qpu_cost_saver",                     # "exact_only", "strict_provable", "certified_balanced", "qpu_cost_saver", "shadow_audit"
    platform="ibm_nighthawk_r2",          # Also "ibm_nighthawk_r3", "IBM_Heavy_Hex", "H1", "H2", "Helios"
    audit_log_path="rosetta_finops_audit.jsonl",
)

hamiltonian = [({63: "Z"}, -1.0), ({64: "Z"}, -1.0), ({63: "Z", 64: "Z"}, 0.5)]
h_sol = presolver.solve_hamiltonian(
    qc,
    hamiltonian,
    mode="combined",                      # or "per_term" for full per-observable breakdown
    job_id="ent-job-001",
    estimated_shots=10_000,
)
print(h_sol.summary())
if h_sol.solved_classically and not h_sol.should_route_to_qpu:
    h_sol.save_json("ent_job_001_solution.json")

# Option B: Unified solve-or-route gate (bypasses QPU submission when policy criteria are satisfied)
outcome = presolver.solve_or_route(
    qc,
    observables=[{63: "Z"}, {64: "Z"}],
    qpu_fallback=lambda c, obs: client.compile(target=c, target_hardware="ibm_nighthawk_r2"),
    output_full_solution=True,            # Set False for lightweight pre-compilation triage only
    estimated_shots=10_000,
)

# Option C: Single-qubit measurement probability marginals P(q=0), P(q=1) at 100+ qubit scale
m_sol = presolver.solve_marginals(qc, qubits=[62, 63, 64, 65], estimated_shots=10_000)
print(m_sol.qubit_marginals[63])          # {'p0': ..., 'p1': ..., 'exp_z': ...}
```

### 4. Server-Side Verification, Clifford Doping, Quantinuum QED & Distance-3 Steane QEC

#### IBM: Spacetime Verification + Clifford Doping *(Annual & Enterprise Licenses Only)*

```python
# One-call server-side precompile + Clifford Doping + calibration-aware Spacetime Verification
verified = client.compile_with_verification(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    epsilon=0.0,
    enable_clifford_doping=True,
    enable_spacetime=True,
    doping_kwargs={"max_doped_gates": 4},
    spacetime_kwargs={
        "mode": "hybrid",                    # "symmetry", "spectator", or "hybrid"
        "spectator_placement": "inflight",   # "inflight" (default) or "terminal"
        "max_ancilla_edge_error": 0.02,      # Optional guardrail when calibration is supplied
        "max_readout_error": 0.05,
    },
    backend=backend,                         # Optional: live hardware calibration metrics
    verify_digest=True,
)

print(client.get_metrics(verified))

# Post-select hardware/Aer shots and recombine Clifford-doped expectation values:
# kept_counts, retention = client.post_select_spacetime_counts(raw_counts, verified, kernel_index=0)
# expval = client.recombine_qpd_expectation(kernel_expvals, verified)
```

#### Quantinuum: QCCD Error Detection, Iceberg QED & Idle-Data DD *(Annual & Enterprise Licenses Only)*

```python
# Hybrid mode: Helios native leakage heralding (or H1/H2 LDGs) + disjoint stabilizers + CPMG DD
qec_res = client.compile_with_verification(
    target=tk_circ,
    target_hardware="quantinuum_helios",
    epsilon=0.0,
    enable_quantinuum_qec=True,
    quantinuum_qec_kwargs={
        "mode": "hybrid",          # "hybrid", "leakage", "symmetry", "iceberg", or "dd"
        "dd_sequence": "cpmg",     # "cpmg", "xy4", or "none"
    },
    verify_digest=True,
)

print(client.get_metrics(qec_res))

# Post-select shots (and automatically decode logical bitstrings in Iceberg mode):
# kept_counts, retention = client.post_select_quantinuum_counts(raw_counts, qec_res)
```

#### Quantinuum: Distance-3 `[[7, 1, 3]]` Steane QEC *(Enterprise License Only)*

```python
# Clifford circuit -> single d_eff=3 Steane circuit (H1 <= 2L, H2 <= 7L, Helios <= 13L)
steane_res = client.compile_with_verification(
    target=clifford_tk_circ,
    target_hardware="quantinuum_helios",
    epsilon=0.0,
    enable_quantinuum_steane=True,
    quantinuum_steane_kwargs={
        "syndrome_interval": 4,
        "qec_scope": "touched",     # "touched" (default) or "all"
        "use_flags": True,          # Flag-assisted syndrome extraction (d_eff=3)
        "dd_sequence": "cpmg",      # "none" (default), "cpmg", or "xy4"
    },
    verify_digest=True,
)

# Server-side offline flag-aware decoding (requires a live Real-Time endpoint;
# accepts PyTKET tuple counts, Qiskit bitstrings, or 2D Stim measurement arrays):
# logical_counts, report = client.decode_steane_counts(raw_counts, steane_res)

# Shallow non-Clifford circuit -> logical Clifford Doping + d_eff=3 Steane ensemble
steane_doped = client.compile_with_verification(
    target=nonclifford_tk_circ,
    target_hardware="quantinuum_helios",
    epsilon=0.0,
    enable_quantinuum_steane=True,
    enable_clifford_doping=True,
    quantinuum_steane_kwargs={
        "measurement_basis": "XX",  # Rotates logical blocks into target Pauli basis before Z readout
        "max_doped_gates": 6,       # Must cover all non-Clifford logical sites
    },
    verify_digest=True,
)

# Importance-weighted shot allocation, batch dispatch, per-kernel decode & unbiased recombination:
# shots_per_kernel = client.allocate_steane_shots(30_000, steane_doped)
# sub = client.submit_to_hardware(steane_doped, backend=q_backend, shots=shots_per_kernel)
# kernel_expvals = []
# for k, raw_k in enumerate(raw_kernel_counts):
#     decoded_k, _ = client.decode_steane_counts(raw_k, steane_doped, kernel_index=k)
#     kernel_expvals.append(client.expectation_from_steane_decoded(decoded_k, support_qubits=[0, 1]))
# expval = client.recombine_qpd_expectation(kernel_expvals, steane_doped)
```

#### Server-Side Capability & SDK Parameter Reference

All pre-solving, verification, mitigation, and QEC passes execute **server-side** inside the private SageMaker container (no extra client-side packages required beyond `rsp-quantum[ibm]` or `rsp-quantum[quantinuum]`).

| Server-Side Capability & License Tier | Invocation Entry Point | Key Parameters *(Defaults)* | Constraints & Usage Notes |
| :--- | :--- | :--- | :--- |
| **Enterprise Classical Pre-Solver** *(Enterprise Only)* | `PreSolvePass.from_policy(...)` (`run`, `solve_hamiltonian`, `solve_marginals`, `solve_or_route`) | `policy` (`"certified_balanced"` \| `"exact_only"` \| `"strict_provable"` \| `"qpu_cost_saver"` \| `"shadow_audit"`), `output_full_solution` (`True`), `mode` (`"combined"` \| `"per_term"`), `max_total_seconds` (`ROSETTA_MAX_REQUEST_SECONDS`), `max_workers` (`None`), `audit_log_path` (`None`) | Standalone pre-compilation module for Qiskit (IBM) and PyTKET (Quantinuum). Dynamic MCMR/Reset/Conditional ops route immediately to `ROUTE_TO_QPU`. Set `ROSETTA_MAX_REQUEST_SECONDS` (e.g., `52` s) on SageMaker 60 s Real-Time endpoints; leave unset on Async Inference / Batch Transform. |
| **IBM Spacetime Verification** *(Annual / Enterprise)* | `compile_with_verification(..., enable_spacetime=True, spacetime_kwargs={...})` | `mode` (`"hybrid"` \| `"symmetry"` \| `"spectator"`), `spectator_placement` (`"inflight"` \| `"terminal"`), `max_stabilizer_checks` (`2`), `max_spectator_probes` (`2`), `spectator_rounds` (`1`), `stabilizer_max_qubits` (`18`), `explicit_zz_symmetries`, `max_ancilla_edge_error`, `max_readout_error` | Auto-symmetry detection runs up to `18` touched qubits on Clifford circuits; pass `explicit_zz_symmetries=[(q1, q2)]` for larger or non-Clifford circuits. Use `submit_to_hardware()` to lock the layout (`preserve_spacetime_lock=True`), and pass `circuit=isa_qc` to `post_select_spacetime_counts()` for name-based register matching. |
| **IBM Clifford Doping** *(Annual / Enterprise)* | `compile_with_verification(..., enable_clifford_doping=True, doping_kwargs={...})` | `max_doped_gates` (`4`, or `64` if `max_gamma` set), `max_gamma` (`None`), `pec_samples` (`100`), `exact_max_terms` (`243`), `selection_policy` (`"min_gamma"` \| `"circuit_order"`), `dope_rx` (`True`), `dope_rzz` (`True`), `deduplicate_samples` (`True`) | Supports partial doping (un-doped gates remain untouched). On Nighthawk, omitting `routing_pass` automatically selects `"single"`. Recombine with `client.recombine_qpd_expectation()`. |
| **Quantinuum QCCD QED / Iceberg / DD** *(Annual / Enterprise)* | `compile_with_verification(..., enable_quantinuum_qec=True, quantinuum_qec_kwargs={...})` | `mode` (`"hybrid"` \| `"leakage"` \| `"symmetry"` \| `"iceberg"` \| `"dd"`), `leakage_strategy` (`"auto"` \| `"gadget"` \| `"heralded"`), `max_symmetry_checks` (`4`), `explicit_symmetries`, `stabilizer_max_qubits` (`20`), `syndrome_interval` (`8`), `dd_sequence` (`"cpmg"` \| `"xy4"` \| `"none"`), `min_idle_layers` (`4`), `allow_capacity_fallback` (`True`) | Mutually exclusive with `enable_quantinuum_steane`. Iceberg requires `k_eff + 4` physical qubits (max `16L` H1, `52L` H2, `94L` Helios) and falls back to `"hybrid"` on overflow or dynamic circuits when `allow_capacity_fallback=True`. On Helios, `leakage_strategy="auto"` outputs `heralded_leakage_qubits` metadata for native zero-ancilla `measure_leaked()` readout. |
| **Quantinuum Distance-3 Steane QEC** *(Enterprise Only)* | `compile_with_verification(..., enable_quantinuum_steane=True, quantinuum_steane_kwargs={...})` | `syndrome_interval` (`4`), `syndrome_rounds_per_check` (`1`), `qec_scope` (`"touched"` \| `"all"`), `qec_after_2q` (`False`), `use_flags` (`True`), `verify_prep` (`True`), `leakage_strategy` (`"auto"` \| `"heralded"` \| `"none"`), `dd_sequence` (`"none"` \| `"cpmg"` \| `"xy4"`), `extra_memory_rounds` (`0`); with doping: `measurement_basis`, `max_doped_gates` (`8`), `max_gamma`, `pec_samples` (`256`), `exact_max_terms` (`243`) | Quantinuum targets only; requires `7*k + 2` physical qubits with flags (`2L` H1, `7L` H2, `13L` Helios). No dynamic mid-circuit resets/conditionals. Standalone mode requires strictly Clifford circuits; logical doping requires complete Cliffordization within `max_doped_gates`/`max_gamma`. `decode_steane_counts()` invokes your live SageMaker Real-Time endpoint. |

**Compatibility Rules:**
* Always invoke QEC/verification through `client.compile_with_verification(...)` (or `compile_and_run(...)` / `compile_batch(...)`) with `routing_pass="single"` or `"double"`—do not pass legacy `routing_pass` strings.
* Do not combine Rosetta's server-side verification/QEC flags with `fire_opal_mode` or other downstream runtime error suppressors; use Core Precompiler outputs (`client.compile(...)`) for those handoffs.

### 5. Porting to Downstream Error Suppression / Mitigation

When `fire_opal_mode` is set in `client.compile_and_run()`, `rsp_client` prepares routing-ready, pre-optimized circuits and configures execution sizing for Q-CTRL Fire Opal:

```python
# Option A: IBM Quantum Functions (`q-ctrl/performance-management`) on Nighthawk
out = client.compile_and_run(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    epsilon=0.01,
    max_operator_error=0.01,
    fire_opal_mode="qiskit_function",
    fire_opal_kwargs={
        "backend_name": "ibm_phoenix",
        "primitive": "sampler",      # or "estimator" with "observables": "Z" * n
        "shots": 2048,
    },
)

# Option B: Standalone `fire-opal` SDK (OpenQASM 2.0 + validate + execute)
out = client.compile_and_run(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    epsilon=0.01,
    fire_opal_mode="fireopal_sdk",
    fire_opal_kwargs={
        "backend_name": "ibm_phoenix",
        "credentials": fo_credentials,
        "validate_circuits": True,
        "shots": 2048,
    },
)
```

*(You can also export any compiled result directly to OpenQASM 2.0 via `client.to_qasm2(result)`.)*

#### Other Downstream Error Suppression & Mitigation Frameworks (Drop-In Compatible)

Because `client.deserialize_result(result)` returns native **Qiskit `QuantumCircuit`** (IBM) or **PyTKET `Circuit`** (Quantinuum) objects and `client.to_qasm2(result)` exports standard **OpenQASM 2.0**, Rosetta Core Precompiler outputs (`client.compile(...)`) plug directly into downstream mitigation and suppression tools without modifying your compilation pipeline:

* **IBM Qiskit Runtime (`SamplerV2` / `EstimatorV2`):** Enable native dynamical decoupling, Pauli twirling, TREX, ZNE, or PEA directly on the ISA circuits returned by `deserialize_result()` (or via `submit_to_hardware(..., sampler=sampler)`).
* **Qiskit Functions Ecosystem:** Pass deserialized Qiskit circuits directly into **Qedma QESEM**, **Algorithmiq TEM**, or **Quantum Elements Orbit**.
* **Open-Source & Cross-Platform Toolkits:** Feed deserialized Qiskit/PyTKET circuits or `client.to_qasm2(result)` directly into **Mitiq** (ZNE, PEC, CDR, DDD), **Quantinuum Qermit** (PyTKET `MitRes`/`MitEx` SPAM & ZNE pipelines), or **Keysight True-Q** (randomized compiling).

*(When using downstream runtime suppression, compile with `client.compile(..., routing_pass="single")` rather than Rosetta's server-side verification/QEC passes so ancillary syndrome/spectator registers do not conflict with downstream noise tailoring.)*

#### Example A: IBM Qiskit Runtime (Dynamical Decoupling, Twirling & ZNE)

```python
from qiskit.quantum_info import SparsePauliOp
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2, EstimatorV2

service = QiskitRuntimeService()
backend = service.backend("ibm_nighthawk_r2")

# 1. Precompile with Rosetta Core Precompiler
result = client.compile(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    routing_pass="single",
    epsilon=0.0,
    backend=backend,
)

# Option 1: SamplerV2 with Dynamical Decoupling + Pauli Twirling via submit_to_hardware()
sampler = SamplerV2(mode=backend)
sampler.options.dynamical_decoupling.enable = True
sampler.options.dynamical_decoupling.sequence_type = "XY4"
sampler.options.twirling.enable_gates = True
sampler.options.twirling.enable_measure = True
# Note: On Nighthawk circuits with fractional rzz gates, also set:
# sampler.options.twirling.group = "local_pauli"

sub = client.submit_to_hardware(result, backend=backend, sampler=sampler, shots=4096)
counts = sub["job"].result()[0].join_data().get_counts()

# Option 2: EstimatorV2 with Resilience Level 2 (TREX + ZNE + Pauli Twirling)
compiled_qc = client.deserialize_result(result)
isa_obs = SparsePauliOp("Z" * qc.num_qubits).apply_layout(compiled_qc.layout)

estimator = EstimatorV2(mode=backend)
estimator.options.resilience_level = 2
estimator.options.dynamical_decoupling.enable = True

job = estimator.run([(compiled_qc, isa_obs)])
expval = float(job.result()[0].data.evs)
```

#### Example B: Mitiq (Zero-Noise Extrapolation on IBM or Quantinuum Circuits)

```python
from mitiq import zne

result = client.compile(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    routing_pass="single",
    epsilon=0.0,
    backend=backend,
)
compiled_qc = client.deserialize_result(result)

def execute(folded_qc):
    # Submit folded_qc with optimization_level=0 so downstream folding is preserved
    qc_meas = folded_qc.copy()
    qc_meas.measure_all()
    counts = sampler.run([qc_meas], shots=4096).result()[0].join_data().get_counts()
    total = sum(counts.values())
    return sum((1 if b.count("1") % 2 == 0 else -1) * c for b, c in counts.items()) / total

mitigated_expval = zne.execute_with_zne(
    compiled_qc,
    execute,
    scale_noise=zne.scaling.fold_gates_at_random,
    factory=zne.inference.LinearFactory(scale_factors=[1.0, 1.5, 2.0]),
)
```

#### Example C: Quantinuum Qermit (SPAM Mitigation on Native PyTKET Circuits)

```python
from qermit import CircuitShots
from qermit.spam import gen_UnCorrelated_SPAM_MitRes

result = client.compile(
    target=tk_circ,
    target_hardware="quantinuum_helios",
    epsilon=0.0,
)
compiled_tk = client.deserialize_result(result)
compiled_tk.measure_all()

spam_mitres = gen_UnCorrelated_SPAM_MitRes(
    backend=quantinuum_backend,
    calibration_shots=1000,
)
mitigated_results = spam_mitres.run([CircuitShots(Circuit=compiled_tk, Shots=4096)])
mitigated_counts = mitigated_results[0].get_counts()
```

### 6. Long-Running Compiles (Streaming & Batch Transform)

Most utility-scale workloads complete in under a few seconds on a standard Real-Time endpoint (e.g., 98Q Helios GHZ in ~272 ms; 520Q Nighthawk r3 GHZ in ~990 ms; 500Q 2D Trotter in ~2.04 s), with automatic gzip payload compression to stay well within SageMaker's 25 MB Real-Time limit.

#### Real-Time Response Streaming (Up to 8 Minutes / 25 MB)
For dense single-circuit compiles that exceed SageMaker's standard 60-second Real-Time timeout, pass `stream=True` to use SageMaker Real-Time response streaming (up to 8 minutes):

```python
result = client.compile(
    target=dense_circuit,
    target_hardware="ibm_nighthawk_r3",
    routing_pass="single",
    epsilon=0.0,
    stream=True,
    verify_digest=True,
)
```

#### SageMaker Batch Transform (Up to 60 Minutes / 100 MB)
For offline pipelines, payloads exceeding 25 MB, or compilations running up to 60 minutes without maintaining a persistent endpoint, use `compile_batch()`:

```python
from rsp_client import RSPClient

client = RSPClient(region_name="us-west-1")  # No running endpoint required

result = client.compile_batch(
    target=large_circuit,
    model_name="rosetta-precompiler-v1",
    s3_input_uri="s3://my-quantum-bucket/in/",
    s3_output_uri="s3://my-quantum-bucket/out/",
    target_hardware="ibm_nighthawk_r3",
    instance_type="ml.c5.2xlarge",
    routing_pass="single",
    epsilon=0.0,
    verify_digest=True,
)
compiled_qc = client.deserialize_result(result)
```

---

## Updating Hardware Calibration Data

Because AWS Marketplace SageMaker containers run with strict network isolation, Rosetta Precompiler includes built-in hardware defaults and resolves **live hardware calibration client-side** inside the SDK—no container rebuild or redeployment required.

Calibration snapshots are cached locally for **24 hours** (`calibration_ttl_seconds=86400`). On IBM targets, snapshots supply live device topology, native gate sets, and optional noise metrics (`edge_errors`, `readout_error`, `t1`, `t2`) for calibration-aware Spacetime Verification; on Quantinuum targets, snapshots supply two-qubit fidelity metrics for approximate synthesis (`epsilon > 0.0`).

### Option 1: Automatic Live Extraction from Your Local Quantum Backend (Recommended)
Pass your authenticated Qiskit backend (IBM Quantum) or PyTKET backend (Quantinuum QNexus) directly to `compile()`, `compile_with_verification()`, or `compile_and_run()`. Your hardware credentials stay strictly on the client; only non-sensitive calibration metadata is extracted:

```python
from qiskit_ibm_runtime import QiskitRuntimeService

service = QiskitRuntimeService()
backend = service.backend("ibm_nighthawk_r2")

# Extracts and caches topology/calibration for 24 hours automatically
result = client.compile(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    backend=backend,
)

# Or compile + calibration-aware Spacetime Verification (Annual/Enterprise) + local submission
run = client.compile_and_run(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    backend=backend,
    enable_spacetime=True,
    shots=4096,
)
```

### Option 2: Hosted Daily Calibration JSON Feed URL
Point `RSPClient` at an internal or S3-presigned JSON feed keyed by `target_hardware`. If the feed is temporarily unreachable, the SDK falls back gracefully to its local cache or built-in defaults:

```python
client = RSPClient(
    endpoint_name="rosetta-precompiler-endpoint",
    region_name="us-west-1",
    calibration_url="https://internal.example.com/quantum/daily_calibration.json",
    calibration_ttl_seconds=86400,
)
```

### Option 3: On-Demand Cache Refresh & Invalidation
Force an immediate pull after a backend recalibration window or clear cached entries:

```python
# Refresh immediately for one target
client.refresh_calibration("ibm_nighthawk_r2", backend=backend)

# Or force refresh on a single compile() call
result = client.compile(
    target=qc,
    target_hardware="ibm_nighthawk_r2",
    backend=backend,
    force_refresh_calibration=True,
)

# Clear cache for one target (or pass None to clear all targets)
client.clear_calibration_cache("ibm_nighthawk_r2")
```

### Option 4: Explicit Per-Compilation `calibration` Override
Pass a custom dictionary on any `compile()`, `compile_with_verification()`, or `compile_batch()` call (highest priority; bypasses cache) and inspect applied metrics via `client.get_metrics(result)`:

```python
# IBM per-compilation override (t1/t2 in seconds, per-edge 2Q error, per-qubit readout error)
ibm_cal = {
    "t1": {"0": 1.85e-4, "1": 2.10e-4, "2": 1.75e-4, "3": 1.90e-4},
    "t2": {"0": 1.20e-4, "1": 1.45e-4, "2": 1.15e-4, "3": 1.30e-4},
    "edge_errors": {"0-1": 0.0021, "1-2": 0.0034},
    "readout_error": {"0": 0.011, "1": 0.014, "2": 0.009, "3": 0.018},
}

# Quantinuum H1 / H2 / Helios override (provide zzphase_fidelity OR two_qubit_error_rate)
quantinuum_cal = {
    "zzphase_fidelity": 0.99921,
}
```

---

## Verified Utility-Scale Benchmarks

Benchmarked against **Vanilla Qiskit Optimization Level 3**, a **Tuned Open-Source Stack**, and **PyTKET Standard** using fresh isolated OS subprocesses on identical hardware coupling maps and native gate sets. Full benchmark details and verification manifests are available at [https://rsp-quantum.com/benchmarks](https://rsp-quantum.com/benchmarks).

* **Isolated Telemetry:** Every engine executes in a fresh isolated OS subprocess reporting pure compilation wall time and peak process RAM (keeping Nighthawk r2/r3 utility-scale workloads between **464.5 MB and 519.4 MB** and Quantinuum Helios 98Q workloads between **290.6 MB and 568.7 MB**).
* **Cryptographic Audit Trail:** Outputs are hashed and archived with deterministic SHA-256 receipts verified reproducible across isolated runs.
* **Simulation & Model Scope:** All fidelity, error-reduction, fault-injection, and classical pre-solver bound metrics below reflect exact mathematical verification and/or noisy simulation benchmarks; live hardware performance depends on real-time device calibration and noise profiles.

### Enterprise Classical Pre-Solver & Pre-QPU Triage Benchmarks *(Enterprise License Only)*

| Validation Suite | Target & Workload | Observed Metric | Verification / Audit Notes |
| :--- | :--- | :--- | :--- |
| **Exact Statevector Parity** | IBM 6Q Mixed Native (Qiskit) & Quantinuum 6Q Native (PyTKET) | Max abs error **`1.67e-16`** (IBM) / **`4.44e-16`** (Quantinuum) | Exact `SHORT_CIRCUIT_EXACT` agreement across full native gate sets in simulation |
| **12Q Statevector Soundness Audit** | 12Q 3L (`0.100π`, `0.120π`), 4L (`0.035π–0.110π`), & 5L (`0.050π`, `0.060π`) | 3L exact (`err=0.000000`); 4L `0.035π–0.050π` verified (`err 0.000013–0.000087 <= Spec <= 0.05`); 6/6 above-ceiling cases routed to QPU | Rescued 4L `0.050π` (`err 0.000016 <= Spec 0.044888 < L1 0.075460`); zero false-positive certifications observed across all 11 test points |
| **Cross-Backend Deterministic Parity** | 20Q, 120Q, & 156Q 6L symmetric chains (bounded approximation) | Native vs. reference deviation **`4.44e-16`**, `Norm² = 0.999809`, **2.5×–9.3×** speedup | Bit-consistent deterministic tie-breaking; tightened spectral bound **`1.95×`** tighter than legacy $L_1$ (`0.4077 → 0.2093`) |
| **Clifford GHZ Scaling (20Q → 520Q)** | H1 (20Q), H2 (56Q), Helios (98Q), Nighthawk r2 (120Q), Heron (156Q), **Nighthawk r3 (520Q)** | Exact `[1.0, 1.0]` in **`0.75–3.41 ms`** (`2.04 ms` at 120Q; `1.56 ms` at 156Q; **`3.41 ms`** at 520Q) | Dedicated wide-register execution up to 520Q; SHA-256 `dea776de0b` (520Q) |
| **Nighthawk r2 120Q Scaling Sweep** | 120Q (`10×12` grid) 4L & 5L Ising ($\theta_x \in [0.20\pi, 0.30\pi]$), standard vs. expanded budgets | 4L `0.20π–0.30π`: **`SHORT_CIRCUIT_EXACT`** (**`9.4–10.8 ms`**); 5L: early **`ROUTE_TO_QPU`** | Early QPU routing in **`37.4–52.5 ms`** (standard budget) / **`168.1–509.7 ms`** (expanded budget) |
| **Heron 156Q & Helios 98Q Sweeps** | Heron 156Q (4L/5L Heavy-Hex Ising) & Helios 98Q (3L/5L Native `PhasedX`/`ZZPhase`) | Heron 4L: **`8.3–8.7 ms`** (`Norm²=1.000000`); Helios 3L/5L: **`8.9 ms`** Exact / **`15.3 ms`** Certified (`0.999985`) | Heron 5L `0.08π` solved under `strict_provable`: `Spec = 0.01798` vs. `L1 = 0.03093` (**`1.72×`** tighter, `25.1 ms`) |
| **Utility-Scale `strict_provable` Rescue Band** | 9 workloads across Nighthawk 120Q (4L), Heron 156Q (5L), & Helios 98Q (5L) at `<= 0.05` bound | **3/9 utility workloads rescued** (`Spec 0.03295–0.04741 <= 0.05 < L1`, **`1.58×–1.85×`** tighter across all 9, `23.6–53.7 ms`) | Avoids **`30,000`** estimated QPU shots vs. legacy $L_1$; Heron `0.088π` `<Z78>=0.9444746809` (`53.06 ms`, SHA-256 `b92a8e936c`); remaining 6/9 cleanly route to QPU |
| **Dynamic MCMR Guardrails** | Nighthawk r2 120Q (`if_test`) & Helios 98Q (`Conditional`) | **`ROUTE_TO_QPU`** in **`0.19 ms`** (IBM) / **`1.72 ms`** (Helios) | Immediate fail-over on dynamic mid-circuit operations |
| **120Q 3-Term Hamiltonian (5 Policies)** | Nighthawk r2 120Q 4L (`0.22π`), `exact_only` → `shadow_audit` | `certified_balanced` / `shadow_audit`: `<H>=-0.284653` (**`36.2–41.8 ms`**, SHA-256 `4fc269c5f3`); `qpu_cost_saver`: `-0.284608` (**`42.5 ms`**) | `exact_only` & `strict_provable` route cleanly in `15.6–23.8 ms`; identical SHA-256 on `shadow_audit` |
| **16Q Marginals Deliverable** | Nighthawk r2 120Q 4L (`0.25π`), central 16-qubit $P(0)/P(1)$ sweep | **`37.3 ms`** (2-worker parallel) vs. `41.8 ms` (1-worker); identical SHA-256 (`5d452d8b7f`) | Avoids **`160,000`** estimated QPU shots at 10,000 shots/observable |
| **Sustained High-Budget Memory & Cap** | Nighthawk r2 120Q 5L (repeated high-budget runs) & 156Q timeout guard | Median **`179.9 ms`**; stable resident RAM (`210.9 → 212.8 → 212.8 → 210.9 MB`, peak `287.4 MB`) | No observed memory leak across repeated runs; `ROSETTA_MAX_REQUEST_SECONDS` triggers clean `ROUTE_TO_QPU` handoff |

#### Utility-Scale `strict_provable` Rescue Band Breakdown (`Bound <= 0.05`)

| Workload | Legacy $L_1 \le 0.05$ | Tightened Spectral $\le 0.05$ | Legacy $L_1$ | Spectral Bound | Tightening | Wall Time | Outcome |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nighthawk 120Q 4L `0.045π`** | `ROUTE_TO_QPU` | `ROUTE_TO_QPU` | 0.08096 | 0.05115 | 1.58× | 24.2 ms | Both QPU |
| **Nighthawk 120Q 4L `0.050π`** | `ROUTE_TO_QPU` | `ROUTE_TO_QPU` | 0.08369 | 0.05233 | 1.60× | 23.6 ms | Both QPU |
| **Nighthawk 120Q 4L `0.055π`** | `ROUTE_TO_QPU` | `ROUTE_TO_QPU` | 0.08876 | 0.05412 | 1.64× | 27.9 ms | Both QPU |
| **Heron 156Q 5L `0.088π`** | `ROUTE_TO_QPU` | **`SHORT_CIRCUIT_CERTIFIED`** | 0.05648 | **0.03295** | **1.71×** | 53.1 ms | **Rescued** |
| **Heron 156Q 5L `0.092π`** | `ROUTE_TO_QPU` | **`SHORT_CIRCUIT_CERTIFIED`** | 0.07769 | **0.04741** | **1.64×** | 49.9 ms | **Rescued** |
| **Heron 156Q 5L `0.096π`** | `ROUTE_TO_QPU` | `ROUTE_TO_QPU` | 0.08378 | 0.05069 | 1.65× | 27.2 ms | Both QPU |
| **Helios 98Q 5L `0.075π`** | `ROUTE_TO_QPU` | **`SHORT_CIRCUIT_CERTIFIED`** | 0.06781 | **0.03665** | **1.85×** | 36.2 ms | **Rescued** |
| **Helios 98Q 5L `0.085π`** | `ROUTE_TO_QPU` | `ROUTE_TO_QPU` | 0.09837 | 0.05692 | 1.73× | 39.7 ms | Both QPU |
| **Helios 98Q 5L `0.092π`** | `ROUTE_TO_QPU` | `ROUTE_TO_QPU` | 0.09124 | 0.05343 | 1.71× | 53.7 ms | Both QPU |

### Track 1A: Strictly Lossless Compilation (`epsilon=0.0`) — IBM Nighthawk r2 (`10×12`, 120Q)

| Workload | Rosetta `ibm_nighthawk_r2` (2Q / 2Q Depth) | Qiskit L3 (2Q / 2Q Depth) | Tuned OSS (2Q / 2Q Depth) | PyTKET Std (2Q / 2Q Depth) | Rosetta Time | Qiskit / PyTKET Time | Formal / Exact Verification |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **7Q QFT** | 43 / **30** | 45 / 36 | **40** / 31 | 75 / 58 | 2.02 s | 0.31 s / 2.03 s | Exact Unitary `1.00000000` · SV `1.0` (`2.7e-14` rad) |
| **12Q QAOA (p=2)** | **75 / 27** | **75 / 27** | **75 / 27** | 154 / 63 | 1.56 s | 0.29 s / 2.58 s | Exact SV `1.00000000` (`1.4e-14` rad) |
| **16Q QFT** | **293 / 110** | 293 / 128 | 293 / 128 | 453 / 195 | 2.26 s | 0.15 s / 0.81 s | Exact SV `1.00000000` (`1.4e-11` rad) |
| **20×20 QV** | **1,062 / 333** | 1,068 / 360 | 1,068 / 360 | 1,269 / 378 | 2.12 s | 0.49 s / 5.78 s | Exact SV `1.00000000` (`4.7e-14` rad) |
| **40Q TFIM** | **195 / 10** | **195 / 10** | **195 / 10** | 390 / 20 | 1.84 s | 0.22 s / 1.20 s | Zero-SWAP · QCEC Verified (0.11 s) |
| **100Q QFT** *(300 s)* | **6,400** / 1,648 | 6,554 / **1,622** | 6,448 / 1,657 | 17,698 / 2,806 | **3.49 s** | 2.53 s / 45.13 s | Lossless (`eps=0.0`) · SHA-256 `007a4c4151` |

### Track 1B: Strictly Lossless Compilation (`epsilon=0.0`) — Quantinuum System Model H2 (`56Q`)

| Workload | Rosetta `quantinuum_h2` (ZZ / 2Q Depth) | Qiskit L3 (`rzz` / 2Q Depth) | Tuned OSS (ZZ / 2Q Depth) | PyTKET Std (ZZ / 2Q Depth) | Rosetta Time | Qiskit / PyTKET Time | Formal / Exact Verification |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **7Q QFT** | **21 / 11** | **21 / 11** | **21 / 11** | 42 / 22 | 1.45 s | 0.20 s / 0.77 s | Exact SV `1.00000000` (`8.8e-15` rad) |
| **12Q QAOA (p=2)** | **36 / 10** | **36 / 10** | **36 / 10** | 72 / 20 | 1.29 s | 0.32 s / 1.31 s | Exact SV `1.00000000` (`8.1e-15` rad) |
| **16Q QFT** | **120 / 29** | **120 / 29** | **120 / 29** | 240 / 58 | 2.75 s | 0.22 s / 4.47 s | Exact SV `1.00000000` (`5.3e-14` rad) |
| **40Q TFIM** | **195 / 10** | **195 / 10** | **195 / 10** | 390 / 20 | 4.37 s | 0.31 s / 9.08 s | Lossless (`eps=0.0`) · SHA-256 `b6a9fbfa8b` |
| **56Q QFT** *(300 s)* | **1,717 / 259** | 874 / 109\* | 1,717 / 259 | 2,210 / 218 | **8.81 s** | 0.37 s / 56.71 s | Lossless (`eps=0.0`) · SHA-256 `c62ff55598` |

*\*Numerical Precision Disclosure: An exact 56Q QFT contains 1,540 controlled-phase gates. Qiskit's `rzz` synthesis silently truncates small rotations, leaving 874 gates. Rosetta preserves IEEE-754 precision while compiling 6.4× faster than PyTKET Std.*

### Tracks 2 & 3: Matched-Fidelity Approximate QFT & Stim-Verified GHZ (Nighthawk r2/r3 & Quantinuum H2)

| Track / Workload | Target | Rosetta (2Q / 2Q Depth) | Qiskit L3 (2Q / 2Q Depth) | Tuned OSS (2Q / 2Q Depth) | PyTKET Std (2Q / 2Q Depth) | Rosetta vs. QK / TK Time | Verification / Error Bound |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **T2: 100Q QFT** *($\epsilon=0.01$, unconstr.)* | `ibm_nighthawk_r2` | **1,965 / 993** | 2,639 / 1,131 | 2,639 / 1,131 | 2,946 / 1,235 | 1.65 s vs. 0.60 / 9.12 s | Matched-fidelity baseline ($\Delta_{\text{op}} \le 3.657$) |
| **T2: 100Q QFT** *($\Delta_{\text{op}} \le 0.01$)* | `ibm_nighthawk_r2` | **4,697** / 1,405 | 5,030 / 1,600 | 4,916 / **1,324** | 6,676 / 1,972 | 3.09 s vs. 1.33 / 15.63 s | Strict analytical bound ($\Delta_{\text{op}} \le 0.0100$) |
| **T2: 56Q QFT** *($\epsilon=0.01$, unconstr.)* | `quantinuum_h2` | **315 / 109** | 364 / 109 | 364 / 109 | 728 / 218 | 2.55 s vs. 0.27 / 15.86 s | Matched-fidelity baseline ($\Delta_{\text{op}} \le 0.589$) |
| **T2: 56Q QFT** *($\Delta_{\text{op}} \le 0.01$)* | `quantinuum_h2` | **584 / 109** | 637 / 109 | 637 / 109 | 1,274 / 218 | 3.88 s vs. 0.31 / 29.41 s | Strict analytical bound ($\Delta_{\text{op}} \le 0.0100$) |
| **T3: 56Q GHZ** *($\epsilon=0.0$)* | `quantinuum_h2` | **55 / 6** | 55 / 55 | — | 55 / 55 | 817 ms vs. 0.21 / 1.27 s | `STIM_EXACT_GHZ_VERIFIED (56Q)` |
| **T3: 120Q GHZ** *($\epsilon=0.0$)* | `ibm_nighthawk_r2` | **119 / 13** | TIMEOUT (>45 s) | — | 143 / 143 | **818 ms** vs. >45 / 0.78 s | `STIM_EXACT_GHZ_VERIFIED (120Q)` |
| **T3: 520Q GHZ** *($\epsilon=0.0$)* | `ibm_nighthawk_r3` | **519 / 41** | TIMEOUT (>45 s) | — | 780 / 565 | **990 ms** vs. >45 / 7.09 s | `STIM_EXACT_GHZ_VERIFIED (520Q)` |

### Track 4: Utility-Scale Non-GHZ & Dynamic QEC-Circuit Compilation (`56Q–500Q`, Lossless `epsilon=0.0`)

| Workload (Cap) | Target | Rosetta (2Q / 2Q Depth) | Qiskit L3 (2Q / 2Q Depth) | PyTKET Std (2Q / 2Q Depth) | Rosetta Time | Qiskit / PyTKET Time | Peak RAM (R / QK / TK MB) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **120Q 2D Trotter** *(60 s)* | `ibm_nighthawk_r2` | **1,090 / 20** | **1,090 / 20** | 2,917 / 289 | **965 ms** | 0.34 s / 4.46 s | 480.1 / 361.2 / 386.8 |
| **120Q 3-Reg QAOA** *(60 s)* | `ibm_nighthawk_r2` | 2,352 / 269 | **2,242 / 249** | 3,699 / 487 | **8.31 s** | 21.56 s / 9.19 s | 492.1 / 367.9 / 388.7 |
| **500Q 2D Trotter** *(45 s)* | `ibm_nighthawk_r3` | **4,775 / 20** | **4,775 / 20** | TIMEOUT (>45 s) | **2.04 s** | 1.14 s / >45 s | 519.4 / 381.8 / — |
| **500Q Dynamic QEC** *(180 s)* | `ibm_nighthawk_r3` | **1,497 / 503** | **1,497 / 503** | CRASH\* | **3.11 s** | 0.63 s / Crash | 510.8 / 395.4 / — |
| **56Q Dynamic QEC** *(60 s)* | `quantinuum_h2` | **165 / 59** | **165 / 59** | **165 / 59** | **1.27 s** | 0.31 s / 4.64 s | 464.5 / 349.8 / 340.5 |

*\*Dynamic Circuit Safety Note: PyTKET's `DefaultMappingPass` raised `RuntimeError (CommutableMeasuresPredicate)` on repeated mid-circuit measurement/reset cycles. On 500Q 3-Regular QAOA under a strict 45 s interactive cap, all three engines exceeded 45 s.*

### Quantinuum Helios (`98Q`) Isolated-Subprocess Benchmarks

| Workload | Rosetta `quantinuum_helios` (ZZ / 2Q Depth) | Qiskit L3 (`rzz` / 2Q Depth) | Tuned OSS (ZZ / 2Q Depth) | PyTKET Std (ZZ / 2Q Depth) | Rosetta Time | Qiskit / PyTKET Time | Peak RAM (R MB) | Verification / Audit Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **98Q GHZ** *($\epsilon=0.0$)* | **97 / 7**‡ | 97 / 97 | — | 97 / 97 | 272 ms | 33 ms / 1.34 s | 411.2 | `STIM_EXACT_GHZ_VERIFIED (98Q)` · SHA-256 `bf239e2d1b` |
| **98Q 1D TFIM d=5** *($\epsilon=0.0$)* | **485 / 10** | **485 / 10** | **485 / 10** | 970 / 20 | 1.42 s | 67 ms / 11.77 s | 430.5 | Lossless (`eps=0.0`) · SHA-256 `078750e17d` |
| **98Q Dynamic QEC-Circuit** *($\epsilon=0.0$)* | **294 / 294** | **294 / 294** | — | **294 / 294** | 802 ms | 66 ms / 5.74 s | 418.7 | Lossless (`eps=0.0`) · SHA-256 `ad8360c58a` |
| **98Q QFT Lossless** *($\epsilon=0.0$)* | **3,565 / 511** | 1,672 / 193\* | 3,565 / 511 | 4,394 / 386 | **9.69 s** | 206 ms / 65.62 s | 568.7 | IEEE-754 Exact · SHA-256 `51d6fa3949` |
| **98Q QFT Approx** *($\Delta_{\text{op}} \le 0.01$)* | **382 / 193** | 1,183 / 193 | **382 / 193** | 2,366 / 386 | **4.01 s** | 146 ms / 32.35 s | 465.1 | Strict bound ($\Delta_{\text{op}} \le 0.0100$) · SHA-256 `9a27167771` |
| **98Q QFT Approx + Angle Floor** | **382 / 193** | — | — | — | **3.09 s** | — | 464.8 | Strict bound ($\Delta_{\text{op}} \le 0.0100$) · SHA-256 `9a27167771`† |

*\*98Q Numerical Precision Disclosure: An exact 98Q QFT contains 4,753 controlled-phase gates. Qiskit L3 silently truncates small rotations, leaving 1,672 gates even at $\epsilon = 0.0$. Rosetta preserves IEEE-754 precision ($-18.9\%$ 2Q gates and $6.8\times$ faster vs. PyTKET Std).*

*†Helios Angle-Floor Check: All surviving rotations exceeded Helios control-system minimums, adding zero residual floor error and reproducing the identical deterministic SHA-256 digest (`9a27167771`).*

*‡Helios Parallel Gate Zones: On Helios's 4 parallel 2Q gate zones, Rosetta's logarithmic-depth GHZ schedule saturates all 4 zones to reach the 26-cycle causal lower bound vs. 97 serial cycles for Qiskit L3 and PyTKET Std ($3.7\times$ physical 2Q cycle reduction).*

### IBM Verification & Clifford Doping Benchmarks *(Annual & Enterprise Licenses Only — Simulated & Isolated Audits)*

| Validation Suite | Target & Workload | Observed Metric | Verification / Audit Notes |
| :--- | :--- | :--- | :--- |
| **Noiseless Ideal Integrity** | Heavy-Hex, Nighthawk r2, `ecr`-only Eagle (4Q–6Q) | `1.000000` ideal reduced-state fidelity (0 collisions, 0 non-ISA gates) | Verified in noiseless simulation across both `inflight` and `terminal` placement |
| **Deterministic Fault Injection** | Nighthawk r2 6Q GHZ (parity checks) | Detected all injected 1Q X-faults in simulation (retention `1.0 → 0.0`) | Native commuting parity checks flagged bit flips on coupled data qubits |
| **Explicit Symmetry Check** | Nighthawk r2 Non-Clifford 6Q GHZ | `1.000000` ideal fidelity; detected all injected 1Q X-faults in simulation | Explicit invariants activate parity verification cleanly |
| **Per-Compile Calibration A/B** | Heterogeneous 12Q square grid, 6Q GHZ (`16,000` simulated shots) | GHZ Z-pop `0.8455 → 0.9345` (**-57.6% error**); retention `55.0% → 96.8%` (**+41.8 pp**) | Avoided degraded couplers and noisy readout qubits in simulated calibration model |
| **Exact QPD Recombination** | Heavy-Hex (4Q Non-Clifford) & Nighthawk r2 (3Q–6Q) | Max ideal error $\le 1.89 \times 10^{-15}$ | Zero discretization variance in ideal testing; zero overhead on pure-Clifford inputs |
| **Sampling Deduplication** | Heavy-Hex (`k=7 → 10` non-Clifford gates, 512 raw samples) | `227` unique kernels (`-55.7%` circuits) | Exact weight consolidation reduces QPU job count |
| **Noisy Aer: Spacetime Only** | Nighthawk r2 6Q GHZ (80% normal + 20% crosstalk burst model) | GHZ Z-pop `0.7805 → 0.9098` (**-58.9% error**) | `77.6%` shot retention with hybrid checks + in-flight spectators |
| **Noisy Aer: Full Composed** | Nighthawk r2 6Q Non-Clifford GHZ (5 trials × 18,000 equal shots) | $\langle X^{\otimes 6} \rangle$ RMSE `0.1637 → 0.1047` (**-36.0% RMSE**) | Full verification enabled across all kernels; `76.1%` retention in simulation |
| **Utility-Scale (100Q)** | Nighthawk r2 (100Q, `k=4` + inflight) | `752.3 ms` total (`326.8 MB` peak RAM) | Reproducible SHA-256 `12415b724c` |
| **Utility-Scale (500Q)** | Nighthawk r3 (500Q, `k=4` + inflight) | `919.3 ms` total (`349.1 MB` peak RAM) | Reproducible SHA-256 `b131093905` |

### Quantinuum QCCD Error Detection, Iceberg QED & Idle-Data DD Benchmarks *(Annual & Enterprise Licenses Only — Simulated & Isolated Audits)*

| Validation Suite | Target & Workload | Observed Metric | Verification / Audit Notes |
| :--- | :--- | :--- | :--- |
| **Noiseless Ideal Integrity** | H1, H2, Helios (4Q/6Q GHZ, 3Q/4Q Non-Clifford) | `1.000000` ideal fidelity / `1.0` retention (0 non-ISA ops) | `5/5` native checks passed in noiseless simulation across hybrid and Iceberg modes |
| **Deterministic Fault Injection** | H2 6Q GHZ & Helios 4Q Non-Clifford (Iceberg `[[6, 4, 2]]`) | Captured all injected 1Q X & Z faults in simulation (retention `1.0 → 0.0`) | Stabilizer and flagged Iceberg checks flagged all single-qubit test faults |
| **Deterministic Leakage Capture** | H2 4Q GHZ & Helios 4Q GHZ | Captured all injected leakage faults in simulation (ret. `1.0 → 0.0`; 0 ancillas on Helios) | Native leakage detection on H2; zero-ancilla native heralding on Helios |
| **Noisy Aer: H2 Hybrid** | H2 6Q GHZ (24,000 shots; $p_{2q}=0.0025$, $p_{\text{leak}}=0.006$) | GHZ Z-pop `0.9602 → 0.9675` (**-18.2% error**) | `84.3%` retention in simulation; combined leakage and parity filtering |
| **Noisy Aer: Helios Hybrid** | Helios 6Q GHZ (24,000 shots; $p_{2q}=0.002$, $p_{\text{leak}}=0.006$) | GHZ Z-pop `0.9602 → 0.9834` (**-58.2% error**) | `91.2%` net retention in simulation; native Helios leakage heralding + disjoint checks |
| **Noisy Aer: Helios Iceberg QED** | Helios 4Q Non-Clifford TFIM `d=4` (`[[6, 4, 2]]`, 24,000 shots) | TVD `0.0294 → 0.0186` (**-36.8% TVD error**) | `71.7%` net retention in simulation (flagged Iceberg + Helios leakage heralding) |
| **Noisy Aer: Idle-Data CPMG DD** | Helios 6Q Staggered Circuit ($\delta = 0.08$ rad/layer, 0 ancillas) | TVD `0.2604 → 0.2380` (**-8.6% TVD error**) | Zero post-selection shot discard and zero extra qubits in simulation |
| **Utility-Scale H2 (`52L → 56P`)** | H2 52Q 1D TFIM `d=3` (Iceberg `[[54, 52, 2]]`) | `532.0 ms` total (`285.7 MB` peak RAM) | `476` ZZPhase · SHA-256 `9bcc1cf93a` |
| **Utility-Scale Helios (`94L → 98P`)** | Helios 94Q 1D TFIM `d=3` (Iceberg `[[96, 94, 2]]`) | `1,148.7 ms` total (`293.5 MB` peak RAM) | `854` ZZPhase · SHA-256 `9c6b99c0b2` |
| **Utility-Scale Helios (94Q Hybrid)** | Helios 94Q 1D TFIM `d=3` (Heralded Leakage + CPMG DD) | `710.3 ms` total (`290.6 MB` peak RAM) | `279` ZZPhase · SHA-256 `34612fba49` |

### Quantinuum Distance-3 `[[7, 1, 3]]` Steane QEC & Logical Clifford Doping Benchmarks *(Enterprise License Only — Simulated & DEM Audits)*

| Validation Suite | Target & Workload | Observed Metric | Verification / Audit Notes |
| :--- | :--- | :--- | :--- |
| **Noiseless Logical Integrity** | Helios 1L Clifford, 2L Bell, 3L GHZ | `1.000000` ideal logical integrity / `1.0` retention (0 non-native ops) | Exact logical phase and statevector equivalence verified in noiseless simulation |
| **Circuit-Level DEM $d_{\text{eff}} = 3$** | 1L–3L Memory/Bell/Clifford/GHZ + **13L → 93P Helios** | **`d_eff = 3`** (`wt1 = 0, wt2 = 0` on all audited circuits); `13L → 93P` in `41.2 ms` (`1,019 ZZPhase`) | Verified via Stim Detector Error Models under standard circuit-level noise assumptions |
| **Exhaustive Single-Fault Audit** | 6 circuits (1L 1r/3r, 2L Bell/Clifford, 3L GHZ) | **`16,595 / 16,595`** tested single faults corrected in simulation (**0 observed logical errors**) | All tested single-qubit and hook faults corrected offline in simulation |
| **Helios Break-Even (100k Sim Shots)** | 1L Memory (`1r–9r`), 2L Bell, 3L GHZ ($p_{2q} = 0.0008$) | 1L `1r`: `0.141% → 0.0232%` (**6.1×**); 1L `9r`: **2.0×**; 2L Bell: **3.1×**; 3L GHZ: **2.7×** | Active QEC maintained flat **`99.10%`** retention across `1 → 9` simulated rounds (`98.31%` Bell, `97.39%` GHZ) |
| **Logical QPD Exact + $d_{\text{eff}} = 3$** | 2L Non-Clifford (`Rz`, `PhasedX`, `ZZPhase`) | Max ideal error $\le 1.11 \times 10^{-16}$ across $\langle ZZ \rangle, \langle XX \rangle, \langle YY \rangle, \langle XZ \rangle$ | **27/27** doped kernels verified `d_eff = 3` via DEM; sampling deduplication `-31.2%` circuits |
| **Equal-Shot Helios Sim RMSE** | 2L Non-Clifford $\langle XX \rangle$ (`5 × 30,000` shots, $p_{2q} = 0.0008$) | RMSE `0.0120 → 0.0098` (**-18.6% RMSE**; bias `0.0119 → 0.0086`) | `98.28%` simulated retention via optimized shot allocation |

---

## Three-Tier Formal Verification Protocol

1. **Tier 1 ($\le 20$ Qubits — Exact Unitary & Statevector Verification):** Exact unitary overlap (`1.00000000` on 7Q QFT) and multi-probe statevector checks confirming `1.00000000` ideal fidelity and constant global phase drift $\le 1.4 \times 10^{-11}\text{ rad}$ across Nighthawk r2 and Quantinuum H2, plus machine-precision Classical Pre-Solver verification (`1.67e-16` IBM Qiskit / `4.44e-16` Quantinuum PyTKET) and 11-point 12Q exact statevector soundness audits against certified spectral bounds.
2. **Tier 2 ($56\text{–}1,000+$ Qubits — Formal Stabilizer & Circuit-Level DEM Audits via Stim):** Formal verification of `56Q H2`, `98Q Helios`, `120Q Nighthawk r2`, `520Q Nighthawk r3`, and `1,000Q` GHZ circuits in milliseconds, circuit-level Detector Error Model (DEM) $d_{\text{eff}} = 3$ audits on `[[7, 1, 3]]` Steane circuits up to `13L → 93P` Helios, and `4.44e-16` cross-backend Pre-Solver parity across 20Q–156Q benchmarks.
3. **Tier 3 ($15\text{–}520$ Qubits — Equivalence Checking & Analytical Bounds):** Automated equivalence checking via MQT QCEC (`40Q TFIM` verified in `0.11 s`), deterministic analytical operator-norm error bounds ($\Delta_{\text{op}} \le 0.0100$) on approximate runs, and outward-rounded analytical spectral error bounds on Enterprise pre-solving deliverables.

---

## SageMaker Container Interface

The Rosetta Precompiler container conforms to standard Amazon SageMaker AI serving conventions:
* **`GET /ping`**: Health check endpoint returning HTTP `200`.
* **`POST /invocations`**: Private compilation and Enterprise pre-solving endpoint invoked via `RSPClient` (supporting Real-Time inference with optional `ROSETTA_MAX_REQUEST_SECONDS` budget protection, Real-Time response streaming up to 8 minutes, and Batch Transform jobs up to 60 minutes with automatic payload compression and cryptographic SHA-256 digest verification).

---

## Contact & Documentation

* **Benchmarks & Formal Verification Dossier:** [https://rsp-quantum.com/benchmarks](https://rsp-quantum.com/benchmarks)
* **Website:** [https://www.rsp-quantum.com](https://www.rsp-quantum.com)
* **Private Evaluation Trials & Technical Support:** [Jallen@rspquantum.com](mailto:Jallen@rspquantum.com)
